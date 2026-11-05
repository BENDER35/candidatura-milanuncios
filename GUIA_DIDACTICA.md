# Guía Didáctica: candidatura_milanuncios.py

## Visión General

Este script automatiza el proceso de candidatura espontánea a ofertas de trabajo en **Milanuncios**. Está diseñado para buscar anuncios según tus parámetros, extraer correos de contacto y enviar candidaturas personalizadas desde Gmail, manteniendo un registro para evitar duplicados.

---

## Arquitectura del Script

El script sigue un flujo de 5 pasos principales:

1. **Carga de configuración** - Lee las variables del archivo `.env`
2. **Scraping** - Busca y extrae anuncios de Milanuncios
3. **Extracción de emails** - Obtiene el correo de contacto de cada anuncio
4. **Filtrado y envío** - Envía candidaturas, evitando duplicados
5. **Registro y resumen** - Guarda el historial y muestra estadísticas

---

## Estructura de Archivos

```
mil_env/
├── candidatura_milanuncios.py    # Script principal
├── .env                          # Configuración (no versionar)
├── enviados.json                 # Historial de envíos (generado automáticamente)
├── cv.pdf                        # Tu currículum (opcional)
├── candidaturas.log              # Logs de ejecución
└── GUIA_DIDACTICA.md             # Esta guía
```

---

## Configuración (.env)

Antes de ejecutar, copia `.env.example` a `.env` y completa tus datos:

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `GMAIL_USER` | Tu dirección de correo Gmail | `usuario@gmail.com` |
| `GMAIL_APP_PASSWORD` | **Contraseña de aplicación** de 16 caracteres (no tu contraseña normal) | `abcd efgh ijkl mnop` |
| `CANDIDATO_NOMBRE` | Tu nombre para el correo | `Rodrigo Caballero` |
| `CANDIDATO_TELEFONO` | Tu teléfono (opcional) | `+34 628861869` |
| `BUSQUEDA` | Término de búsqueda en Milanuncios | `administrativo` |
| `PROVINCIA` | Provincia (dejar vacío = toda España) | `madrid` |
| `MAX_ANUNCIOS` | Máximo de anuncios a procesar | `30` |
| `DELAY_ENTRE_PETICIONES` | Segundos de espera entre peticiones | `3` |
| `MODO_PRUEBA` | `true` = solo muestra, no envía | `false` |
| `DIAS_ENTRE_REENVIOS` | Días antes de reenviar a mismo email | `30` |
| `LOG_LEVEL` | Nivel de logging (INFO, DEBUG, WARNING) | `INFO` |

**⚠️ Importante para Gmail:**
Para usar Gmail, debes habilitar la verificación en 2 pasos y generar una **"contraseña de aplicación"** en la configuración de tu cuenta Google. Nunca uses tu contraseña normal.

---

## Flujo de Ejecución Detallado

### 1. Inicialización y Validación

Al iniciar, el script:

1. Configura el logging (consola + archivo `candidaturas.log`)
2. Carga las variables de entorno
3. Valida la configuración mínima (GMAIL_USER, BUSQUEDA, etc.)
4. Genera un `SESSION_ID` único para correlacionar los logs

Si la validación falla, el script se detiene y muestra los errores.

### 2. Scraping de Milanuncios

El script busca páginas de resultados sucesivamente hasta alcanzar `MAX_ANUNCIOS`:

```text
Página 1 → Página 2 → Página 3 → ... → Página N
```

**¿Cómo funciona?**

- Construye la URL con tu búsqueda y provincia
- Realiza peticiones HTTP con User-Agent aleatorio (rotación)
- Analiza el HTML buscando contenedores de anuncios
- Los selectores CSS probados:
  - `article.ma-AdCard` (layout moderno)
  - `article[class*='AdCard']` (variantes)
  - `div.aditem-detail` (layout legacy)
  - `li.ma-AdCard` (otro formato)

- Por cada tarjeta de anuncio:
  - Extrae el título y URL
  - Visita la página del anuncio (con delay aleatorio)
  - Extrae el email de contacto

### 3. Extracción de Emails

El extracción intenta múltiples métodos en orden:

1. **Buscar en todo el texto de la página** - Usa expresión regular para encontrar `nombre@dominio.com`, luego filtra dominios genéricos
2. **Atributos `mailto:`** - Busca enlaces `<a href="mailto:...">`
3. **Atributos `data-email`** - Busca `data-email="email@dominio.com"`
4. **Atributos `data-contact`** - Busca `data-contact` con email

**Mejora importante:** El script ahora calcula un "score" (0.0 a 1.0) para cada email:
- +0.2 si el nombre de usuario tiene 3-20 letras
- -0.3 si parece genérico (info@, contacto@, etc.)
- -0.2 si es dominio free (gmail.com, outlook.com)

Se prioriza el email con mejor score.

### 4. Filtrado y Envío

Una vez encontrados los anuncios:

1. **Cargar registro** - Lee `enviados.json` para saber qué correos ya contactaron
2. **Filtrar por tiempo** - `ya_contactado()` verifica si fue hace menos de `DIAS_REENVIO` (30 días por defecto)
3. **Ordenar por score** - Los emails con mejor calidad se envían primero
4. **Enviar candidatura** - `enviar_candidatura()`:
   - Genera asunto y cuerpo personalizados
   - Adjunta `cv.pdf` si existe
   - Si `MODO_PRUEBA=true`, solo muestra el correo (no envía)
   - Si `MODO_PRUEBA=false`, conecta a SMTP Gmail y envía
   - Espera 5-10 segundos entre envíos

### 5. Registro y Resumen

Al finalizar:

- Cada envío exitoso se guarda en `enviados.json` con:
  - `fecha` (ISO format)
  - `titulo` del anuncio
  - `url` completa
- Se muestra un resumen con:
  - Total de anuncios procesados
  - Candidades enviadas
  - Omitidos (duplicados recientes)
  - Fallos en envío

---

## Características Principales Mejoradas

### Retry Automático (tenacity)

Las peticiones de red incluyen reintentos automáticos con backoff exponencial:
- Intento 1: inmediato
- Intento 2: después de 4 segundos
- Intento 3: después de 8 segundos
- Máximo 3 intentos antes de fallar

Esto maneja fallos intermitentes de red o bloqueos temporales.

### Rotación de Headers

Además del User-Agent, el script rota:
- `Accept-Language` (distintos idiomas)
- `Accept-Encoding`
- `Referer` (variados sitios)

Esto hace el tráfico más difícil de detectar y bloquear.

### Score de Calidad de Email

No se toma el primer email encontrado al azar. El script evalúa cada email encontrado y prioriza:
- Emails con nombres de usuario "naturales" (ej: `juan.perez@empresa.com`)
- Evita emails genéricos de soporte o recursos humanos
- Penaliza dominios free

### Manejo Robusto de Errores

- Try/except en todas las operaciones críticas
- Logging estructurado con niveles (INFO, WARNING, ERROR, DEBUG)
- IDs de sesión para correlacionar ejecuciones
- Fallos en envío no detienen el proceso completo

---

## Modo Prueba vs Modo Real

| Modo | Comportamiento |
|------|----------------|
| `MODO_PRUEBA=true` | El script muestra qué correos se enviarían pero **no los envía**. Ideal para probar configuración y scraping. |
| `MODO_PRUEBA=false` | **Envía de verdad** las candidaturas. Requiere GMAIL_USER y GMAIL_APP_PASSWORD válidos. |

**Siempre comienza con `MODO_PRUEBA=true`** para verificar que el scraping y la configuración funcionen correctamente.

---

## Solución de Problemas

### Problema: "Error de autenticación Gmail"
**Causa:** Contraseña de aplicación incorrecta o GMAIL_USER mal configurado.
**Solución:** Verifica generando una nueva contraseña de aplicación en Google Account → Security → App passwords.

### Problema: "No se encontraron anuncios con email"
**Causa:** Milanincios cambió su HTML o la búsqueda es muy específica.
**Solución:** 
- Prueba con términos de búsqueda más amplios
- Ejecuta en modo `MODO_PRUEBA=true` para ver qué encuentra el scraper
- Revisa `candidaturas.log` para debugging

### Problema: "El script se detiene después de pocas páginas"
**Causa:** Milanuncios está bloqueando las peticiones.
**Solución:**
- Aumenta `DELAY_ENTRE_PETICIONES` en `.env`
- Verifica tu IP no tenga restricciones
- El script incluye retry automático para casos intermitentes

### Problema: "¿Puedo usar otro correo en lugar de Gmail?"
**Respuesta:** El script está optimizado para Gmail con SMTP en puerto 587 + TLS. Para otros proveedores, se necesitarían ajustes en la sección de `enviar_candidatura()`.

---

## Personalización Avanzada

### Añadir Nuevos Selectores CSS

Si Milanuncios cambia su diseño, puedes añadir nuevos selectores en la función `scrape_anuncios()`:

```python
tarjetas = (
    soup.select("article.ma-AdCard")
    or soup.select("article[class*='AdCard']")
    or soup.select("div.aditem-detail")
    or soup.select("li.ma-AdCard")
    or soup.select("div.job-listings > div")  # Tu nuevo selector
)
```

### Modificar la Plantilla de Correo

Edita la función `generar_correo()` para cambiar el asunto/cuerpo. Puedes añadir personalización por sector o experiencia.

### Cambiar el Umbral de Score

En `extraer_email_anuncio()`, la función `scor_email()` determina qué email tomar. Modifica los pesos para ajustar la preferencia.

---

## Próximas Posibles Mejoras (No Implementadas en Versión Actual)

- Integración con Selenium/Playwright para renderizado JavaScript
- Detección automática de CAPTCHAs
- Envío a múltiples destinatarios por anuncio
- Informe estadístico en tiempo real
- Integración con APIs de ofertas de empleo
- Interface gráfica (GUI) con Tkinter o Web

---

## Licencia

Script de código abierto para uso personal. Modifica y distribuye libremente, pero recuerda respetar los términos de Milanuncios y las políticas de envío de spam de Gmail.