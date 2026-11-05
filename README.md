# Candidaturas Espontáneas — Milanuncios

Script Python que busca ofertas de trabajo en Milanuncios, extrae los correos de contacto de los anuncios y envía candidaturas espontáneas personalizadas desde Gmail.

---

## Estructura del proyecto

```
sc_mil_emp/
├── candidatura_milanuncios.py   # Script principal
├── .env.example                 # Plantilla de configuración
├── .env                         # Tu configuración (NO subir a Git)
├── cv.pdf                       # Tu CV (opcional, se adjuntará automáticamente)
├── requirements.txt             # Dependencias Python
├── enviados.json                # Registro automático de envíos (se crea al ejecutar)
└── candidaturas.log             # Log de ejecución (se crea al ejecutar)
```

---

## Instalación

```bash
# 1. Instalar dependencias
python3 -m pip install -r requirements.txt

# 2. Copiar y configurar el archivo de entorno
cp .env.example .env
nano .env   # o cualquier editor de texto
```

---

## Configuración del archivo `.env`

| Variable | Descripción | Ejemplo |
|---|---|---|
| `GMAIL_USER` | Tu dirección Gmail | `tucorreo@gmail.com` |
| `GMAIL_APP_PASSWORD` | Contraseña de aplicación de 16 dígitos | `abcd efgh ijkl mnop` |
| `CANDIDATO_NOMBRE` | Tu nombre completo | `Ana García López` |
| `CANDIDATO_TELEFONO` | Tu teléfono de contacto | `+34 600 123 456` |
| `BUSQUEDA` | Término de búsqueda | `administrativo`, `cocina`, `informatica` |
| `PROVINCIA` | Provincia a filtrar (vacío = España entera) | `madrid`, `barcelona` |
| `MAX_ANUNCIOS` | Límite de anuncios a procesar | `30` |
| `DELAY_ENTRE_PETICIONES` | Segundos entre peticiones web | `3` |
| `MODO_PRUEBA` | `true` = no envía correos, solo muestra | `true` / `false` |
| `DIAS_ENTRE_REENVIOS` | Días antes de volver a contactar el mismo email | `30` |

### ⚠️ Cómo obtener la Contraseña de Aplicación de Gmail

1. Ve a tu [Cuenta de Google](https://myaccount.google.com/)
2. **Seguridad** → **Verificación en dos pasos** → actívala si no lo está
3. Busca **Contraseñas de aplicaciones**
4. Crea una nueva contraseña (elige "Otra" y ponle nombre "Candidaturas")
5. Copia los 16 caracteres al campo `GMAIL_APP_PASSWORD` del `.env`

---

## Uso

```bash
# Modo prueba (recomendado primero) — solo muestra, no envía
python3 candidatura_milanuncios.py

# Cuando estés listo, cambia MODO_PRUEBA=false en .env y vuelve a ejecutar
python3 candidatura_milanuncios.py
```

---

## Funcionamiento interno

```
┌─────────────────────────────────────────────────────────┐
│  1. Lee configuración desde .env                        │
│  2. Busca anuncios en Milanuncios (con paginación)      │
│  3. Visita cada anuncio y extrae el email de contacto   │
│  4. Filtra emails ya contactados (enviados.json)        │
│  5. Envía candidatura personalizada por SMTP+TLS        │
│  6. Registra cada envío exitoso en enviados.json        │
│  7. Guarda log completo en candidaturas.log             │
└─────────────────────────────────────────────────────────┘
```

---

## Notas importantes

- **CV**: Coloca tu CV como `cv.pdf` en la misma carpeta. Se adjuntará automáticamente.
- **Anti-duplicados**: El script guarda en `enviados.json` los correos ya contactados y no vuelve a escribirles hasta pasado el tiempo configurado en `DIAS_ENTRE_REENVIOS`.
- **Límites de Gmail**: Gmail permite ~500 correos/día desde SMTP. No abuses.
- **Delays**: El script espera entre peticiones web para no sobrecargar Milanuncios.
- **RGPD**: Solo envía a emails publicados voluntariamente por anunciantes que buscan candidatos.

---

## Personalizar la plantilla del correo

Edita la función `generar_correo()` en `candidatura_milanuncios.py` para adaptar el texto a tu perfil profesional.
