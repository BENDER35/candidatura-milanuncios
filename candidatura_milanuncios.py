#!/usr/bin/env python3
"""
candidatura_milanuncios.py
===========================
Script para enviar candidaturas espontáneas a ofertas de trabajo
publicadas en Milanuncios.

Flujo:
  1. Busca anuncios de empleo en Milanuncios según los parámetros del .env
  2. Extrae el correo de contacto de cada anuncio (si lo tiene)
  3. Filtra los correos ya contactados recientemente (registro en enviados.json)
  4. Envía una candidatura personalizada desde Gmail vía SMTP + TLS
  5. Registra el envío para no duplicarlo

Uso:
  1. Copia .env.example → .env y rellena tus datos
  2. Coloca tu CV en la misma carpeta como "cv.pdf" (opcional)
  3. Ejecuta: python3 candidatura_milanuncios.py

Requisitos:
  pip install requests beautifulsoup4 lxml python-dotenv tenacity
"""

import os
import re
import json
import time
import smtplib
import logging
import random
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from urllib.parse import quote_plus, urljoin
from typing import Optional, Dict, List, Tuple

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# ─────────────────────────────────────────────────────────────
#  Configuración de logging
# ─────────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("candidaturas.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# IDs de sesión únicos para correlacionar logs
SESSION_ID = f"run-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

# ─────────────────────────────────────────────────────────────
#  Carga de variables de entorno
# ─────────────────────────────────────────────────────────────
load_dotenv()

GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
CANDIDATO_NOMBRE = os.getenv("CANDIDATO_NOMBRE", "Candidato/a")
CANDIDATO_TELEFONO = os.getenv("CANDIDATO_TELEFONO", "")
BUSQUEDA = os.getenv("BUSQUEDA", "administrativo")
PROVINCIA = os.getenv("PROVINCIA", "")
MAX_ANUNCIOS = int(os.getenv("MAX_ANUNCIOS", "30"))
DELAY_PETICIONES = int(os.getenv("DELAY_ENTRE_PETICIONES", "3"))
MODO_PRUEBA = os.getenv("MODO_PRUEBA", "true").lower() == "true"
DIAS_REENVIO = int(os.getenv("DIAS_ENTRE_REENVIOS", "30"))

REGISTRO_FILE = Path("enviados.json")
CV_PATH = Path("cv.pdf")

BASE_URL = "https://www.milanuncios.com"

# User-Agents rotativos para evitar bloqueos
USER_AGENTS = [
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
]

# ─────────────────────────────────────────────────────────────
#  Plantilla del correo de candidatura
# ─────────────────────────────────────────────────────────────


def generar_correo(titulo_anuncio: str) -> tuple[str, str]:
    """Devuelve (asunto, cuerpo) para la candidatura espontánea."""
    asunto = f"Candidatura espontánea — {CANDIDATO_NOMBRE}"

    cuerpo = f"""\
Estimado/a responsable de selección,

Me pongo en contacto con usted tras encontrar su anuncio "{titulo_anuncio}" en Milanuncios y quisiera presentar mi candidatura espontánea para formar parte de su equipo.

Soy {CANDIDATO_NOMBRE} y estoy muy interesado/a en las oportunidades que pueda ofrecer su empresa. Adjunto mi currículum vitae para que puedan valorar mi perfil.

Quedo a su disposición para cualquier consulta o para concertar una entrevista en el momento que les resulte más conveniente.

Un cordial saludo,

{CANDIDATO_NOMBRE}
{CANDIDATO_TELEFONO}
{GMAIL_USER}
"""
    return asunto, cuerpo


# ─────────────────────────────────────────────────────────────
#  Registro de envíos (evita duplicados)
# ─────────────────────────────────────────────────────────────


def cargar_registro() -> dict:
    """Carga el historial de correos enviados desde el fichero JSON."""
    if REGISTRO_FILE.exists():
        with open(REGISTRO_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_registro(registro: dict) -> None:
    """Persiste el historial de correos enviados."""
    with open(REGISTRO_FILE, "w", encoding="utf-8") as f:
        json.dump(registro, f, ensure_ascii=False, indent=2)


def ya_contactado(email: str, registro: dict) -> bool:
    """Devuelve True si el correo fue contactado hace menos de DIAS_REENVIO días."""
    if email not in registro:
        return False
    ultima = datetime.fromisoformat(registro[email]["fecha"])
    return datetime.now() - ultima < timedelta(days=DIAS_REENVIO)


def registrar_envio(email: str, titulo: str, url: str, registro: dict) -> None:
    """Añade o actualiza la entrada en el historial."""
    registro[email] = {
        "fecha": datetime.now().isoformat(),
        "titulo": titulo,
        "url": url,
    }
    guardar_registro(registro)


# ─────────────────────────────────────────────────────────────
#  Utilidades de HTTP y retry
# ─────────────────────────────────────────────────────────────

import tenacity

from typing import cast


@tenacity.retry(
    wait=tenacity.wait_exponential(multiplier=1, min=4, max=10),
    stop=tenacity.stop_after_attempt(3),
    retry=tenacity.retry_if_exception_type((requests.RequestException,)),
    before_sleep=tenacity.before_sleep_log(log, logging.WARNING),
)
def obtener_pagina(url: str, session: requests.Session) -> requests.Response:
    """Obtiene una página con reintentos automáticos y headers rotativos."""
    headers = obtener_headers()
    log.debug(f"🌐 Solicitando {url} con User-Agent: {headers['User-Agent'][:30]}...")
    resp = session.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp


def obtener_headers() -> dict:
    """Genera cabeceras HTTP realistas con User-Agent aleatorio y rotación adicional."""
    ua_index = random.randint(0, len(USER_AGENTS) - 1)
    user_agent = USER_AGENTS[ua_index]

    # Rotar Accept-Language y Accept-Charset para mayor realismo
    idiomas = ["es-ES,es;q=0.9,en;q=0.8", "es-ES,es;q=0.8,en;q=0.7", "en-US,en;q=0.6"]
    accept_language = random.choice(idiomas)

    referers = [BASE_URL, "https://www.google.com/", "https://es.wikipedia.org/"]
    referer = random.choice(referers)

    return {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": accept_language,
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Referer": referer,
    }


def extraer_emails_texto(texto: str) -> List[str]:
    """Extrae todas las direcciones de email de un texto."""
    patron = r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
    found = list(set(re.findall(patron, texto)))
    # Filtrar emails genéricos de Milanuncios y proveedores conocidos
    excluidos = {"milanuncios.com", "coches.net", "motos.net", "motor.es", "gmail.com", "outlook.com"}
    filtrados = [e for e in found if not any(d in e for d in excluidos)]
    return filtrados


def scor_email(email: str) -> float:
    """Devuelve una puntuación de calidad del email (0.0 a 1.0).
    Mayores scores son más likely que sean contactos directos."""
    score = 0.5  # baseline
    # Priorizar emails de dominio .com con nombre corto
    if re.match(r"^[a-z]{3,20}\.[a-z]{2,5}$", email.split("@")[0]):
        score += 0.2
    # Penalizar emails genéricos
    if any(x in email for x in ["info@", "contacto@", "rrHh.", "humano"]):
        score -= 0.3
    # Penalizar dominios free
    if email.split("@")[1] in {"gmail.com", "yahoo.com", "outlook.com"}:
        score -= 0.2
    return max(0.0, min(1.0, score))


def extraer_email_anuncio(session: requests.Session, url: str) -> Optional[Dict[str, str]]:
    """Extrae el correo de contacto de un anuncio individual.

    Devuelve un dict con {'email': str, 'score': float} o None.
    Prioriza emails con mejor score de calidad.
    """
    try:
        resp = obtener_pagina(url, session)
    except Exception as e:
        log.debug(f"Error al obtener anuncio {url}: {e}")
        return None

    soup = BeautifulSoup(resp.text, "lxml")

    # 1. Buscar en el texto completo de la página
    emails = extraer_emails_texto(soup.get_text())

    if emails:
        # Calificar y ordenar emails por calidad
        scored = [(e, scor_email(e)) for e in emails]
        scored.sort(key=lambda x: x[1], reverse=True)
        best_email = scored[0][0]
        log.debug(f"  📧 Email encontrado (score {scor_email(best_email):.2f}): {best_email}")
        return {"email": best_email, "score": scor_email(best_email)}

    # 2. Buscar en atributos mailto:
    for a in soup.find_all("a", href=True):
        if a["href"].startswith("mailto:"):
            raw = a["href"].replace("mailto:", "").split("?")[0].strip()
            return {"email": raw, "score": scor_email(raw)}

    # 3. Buscar en atributos data-email
    for el in soup.find_all(attrs={"data-email": True}):
        raw = el["data-email"]
        return {"email": raw, "score": scor_email(raw)}

    # 4. Buscar en atributos data-contact
    for el in soup.find_all(attrs={"data-contact": True}):
        raw = el["data-contact"]
        if "@" in raw:
            return {"email": raw, "score": scor_email(raw)}

    return None


# ─────────────────────────────────────────────────────────────
#  Scraping de Milanuncios
# ─────────────────────────────────────────────────────────────


def construir_url_busqueda(pagina: int = 1) -> str:
    """Construye la URL de búsqueda de empleo en Milanuncios."""
    termino = quote_plus(BUSQUEDA)
    if PROVINCIA:
        url = f"{BASE_URL}/trabajo/{termino}-en-{PROVINCIA}/?fromSearch=1&pagina={pagina}"
    else:
        url = f"{BASE_URL}/trabajo/{termino}/?fromSearch=1&pagina={pagina}"
    return url


def scrape_anuncios(session: requests.Session) -> List[Dict[str, str]]:
    """
    Raspa las páginas de resultados de Milanuncios y devuelve
    una lista de dicts con {titulo, url, email, score}.
    """
    anuncios_encontrados = []
    pagina = 1

    while len(anuncios_encontrados) < MAX_ANUNCIOS:
        url_busqueda = construir_url_busqueda(pagina)
        log.info(f"📄 Buscando página {pagina}: {url_busqueda}")

        try:
            resp = obtener_pagina(url_busqueda, session)
        except Exception as e:
            log.error(f"Error al acceder a la página de búsqueda: {e}")
            break

        soup = BeautifulSoup(resp.text, "lxml")

        # Selectores de los listados de anuncios en Milanuncios
        tarjetas = (
            soup.select("article.ma-AdCard")
            or soup.select("article[class*='AdCard']")
            or soup.select("div.aditem-detail")
            or soup.select("li.ma-AdCard")
        )

        if not tarjetas:
            log.warning("No se encontraron más anuncios en esta página.")
            break

        for tarjeta in tarjetas:
            if len(anuncios_encontrados) >= MAX_ANUNCIOS:
                break

            # Extraer enlace del anuncio
            enlace = tarjeta.find("a", href=True)
            if not enlace:
                continue
            href = enlace["href"]
            url_anuncio = urljoin(BASE_URL, href)

            # Extraer título
            titulo_tag = (
                tarjeta.find("h2")
                or tarjeta.find("h3")
                or tarjeta.find(class_=re.compile(r"title|Title|heading"))
            )
            titulo = titulo_tag.get_text(strip=True) if titulo_tag else "Oferta de empleo"

            # Visitar el anuncio para extraer el email (con delay)
            delay = DELAY_PETICIONES + random.uniform(0.5, 2.0)
            time.sleep(delay)
            email_data = extraer_email_anuncio(session, url_anuncio)

            if email_data:
                anuncios_encontrados.append({
                    "titulo": titulo,
                    "url": url_anuncio,
                    "email": email_data["email"],
                    "score": email_data["score"],
                })
                log.info(f"  ✅ Email encontrado: {email_data['email']} (score:{email_data['score']:.2f}) | {titulo[:60]}")
            else:
                log.debug(f"  ⚠️  Sin email visible: {titulo[:60]}")

        pagina += 1
        time.sleep(DELAY_PETICIONES + random.uniform(1, 3))

    return anuncios_encontrados


# ─────────────────────────────────────────────────────────────
#  Envío de correos
# ─────────────────────────────────────────────────────────────


def enviar_candidatura(destinatario: str, titulo: str) -> bool:
    """
    Envía la candidatura espontánea al destinatario indicado.
    Adjunta el CV si existe cv.pdf en la carpeta del script.
    Devuelve True si el envío fue exitoso.
    """
    asunto, cuerpo = generar_correo(titulo)

    msg = MIMEMultipart()
    msg["From"] = GMAIL_USER
    msg["To"] = destinatario
    msg["Subject"] = asunto
    msg["Reply-To"] = GMAIL_USER

    msg.attach(MIMEText(cuerpo, "plain", "utf-8"))

    # Adjuntar CV si existe
    if CV_PATH.exists():
        try:
            with open(CV_PATH, "rb") as f:
                parte = MIMEBase("application", "octet-stream")
                parte.set_payload(f.read())
            encoders.encode_base64(parte)
            filename = f"{CANDIDATO_NOMBRE.replace(' ', '_')}_CV.pdf"
            parte.add_header(
                "Content-Disposition",
                f'attachment; filename="{filename}"',
            )
            msg.attach(parte)
            log.debug("  📎 CV adjuntado.")
        except Exception as e:
            log.warning(f"  ⚠️  No se pudo adjuntar el CV: {e}")

    if MODO_PRUEBA:
        log.info(f"  🧪 [MODO PRUEBA] Correo listo para → {destinatario}")
        log.info(f"     Asunto: {asunto}")
        return True  # Simula éxito sin enviar

    # Envío real con manejo de conexión robusto
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            smtp.sendmail(GMAIL_USER, destinatario, msg.as_string())
        log.info(f"  📧 Enviado correctamente → {destinatario}")
        return True
    except smtplib.SMTPAuthenticationError:
        log.error("❌ Error de autenticación Gmail. Comprueba GMAIL_USER y GMAIL_APP_PASSWORD en .env")
        return False
    except smtplib.SMTPException as e:
        log.error(f"  ❌ Error SMTP al enviar a {destinatario}: {e}")
        return False
    except Exception as e:
        log.error(f"  ❌ Error inesperado al enviar a {destinatario}: {e}")
        return False


# ─────────────────────────────────────────────────────────────
#  Validaciones de configuración
# ─────────────────────────────────────────────────────────────


def validar_config() -> bool:
    """Comprueba que la configuración mínima esté presente."""
    errores = []
    if not GMAIL_USER or "@" not in GMAIL_USER:
        errores.append("GMAIL_USER no configurado o inválido.")
    if not MODO_PRUEBA and (not GMAIL_APP_PASSWORD or len(GMAIL_APP_PASSWORD.replace(" ", "")) < 16):
        errores.append("GMAIL_APP_PASSWORD no configurado (necesario cuando MODO_PRUEBA=false).")
    if not BUSQUEDA:
        errores.append("BUSQUEDA no puede estar vacío.")
    if errores:
        for e in errores:
            log.error(f"⚠️  Config: {e}")
        return False
    return True


# ─────────────────────────────────────────────────────────────
#  Punto de entrada principal
# ─────────────────────────────────────────────────────────────


def main():
    log.info("=" * 60)
    log.info("  CANDIDATURAS ESPONTÁNEAS — Milanuncios")
    log.info("=" * 60)
    log.info(f"  Búsqueda   : {BUSQUEDA}")
    log.info(f"  Provincia  : {PROVINCIA or 'toda España'}")
    log.info(f"  Max anuncios: {MAX_ANUNCIOS}")
    log.info(f"  Modo prueba: {'SÍ (no se envían correos)' if MODO_PRUEBA else 'NO — ENVÍO REAL'}")
    log.info(f"  Session ID : {SESSION_ID}")
    log.info("=" * 60)

    if not validar_config():
        log.error("Corrige la configuración en el archivo .env y vuelve a ejecutar.")
        return

    registro = cargar_registro()
    session = requests.Session()

    # ── 1. Scraping ──
    log.info("\n🔍 Iniciando búsqueda en Milanuncios...\n")
    anuncios = scrape_anuncios(session)

    if not anuncios:
        log.warning("No se encontraron anuncios con email de contacto.")
        return

    log.info(f"\n📋 Anuncios con email encontrados: {len(anuncios)}\n")

    # ── 2. Filtrado y envío ──
    enviados = 0
    omitidos = 0
    fallos = 0

    # Ordenar por score (mejor calidad primero)
    anuncios_ordenados = sorted(anuncios, key=lambda x: x.get("score", 0), reverse=True)

    for anuncio in anuncios_ordenados:
        email = anuncio["email"].lower()
        titulo = anuncio["titulo"]
        url = anuncio["url"]
        score = anuncio.get("score", 0)

        if ya_contactado(email, registro):
            log.info(f"⏭️  Omitido (contactado recientemente): {email}")
            omitidos += 1
            continue

        log.info(f"\n📨 Enviando candidatura (score {score:.2f}):")
        log.info(f"   Destino : {email}")
        log.info(f"   Anuncio : {titulo[:70]}")

        exito = enviar_candidatura(email, titulo)

        if exito:
            registrar_envio(email, titulo, url, registro)
            enviados += 1
            # Pausa entre envíos para no saturar el servidor SMTP
            time.sleep(random.uniform(5, 10))
        else:
            fallos += 1
            log.warning(f"  ❌ Fallo al enviar a {email}")

    # ── 3. Resumen ──
    log.info("\n" + "=" * 60)
    log.info("  RESUMEN FINAL")
    log.info("=" * 60)
    log.info(f"  Anuncios procesados : {len(anuncios)}")
    log.info(f"  Candidaturas enviadas: {enviados}")
    log.info(f"  Omitidos (duplicados): {omitidos}")
    log.info(f"  Fallos en envío     : {fallos}")
    if MODO_PRUEBA:
        log.info("\n  ⚠️  MODO PRUEBA activo: cambia MODO_PRUEBA=false en .env para enviar de verdad.")
    log.info("=" * 60)


if __name__ == "__main__":
    main()