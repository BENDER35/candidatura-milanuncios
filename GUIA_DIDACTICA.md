# Didactic Guide: candidatura_milanuncios.py

## Overview

This script automates the spontaneous job application process on **Milanuncios**. It is designed to search for ads according to your parameters, extract contact emails, and send personalized applications from Gmail, keeping a record to avoid duplicates.

---

## Script Architecture

The script follows a 5-step main flow:

1. **Configuration loading** - Reads variables from the `.env` file
2. **Scraping** - Searches and extracts Milanuncios job ads
3. **Email extraction** - Gets the contact email from each ad
4. **Filtering and sending** - Sends applications, avoiding duplicates
5. **Registration and summary** - Saves the history and shows statistics

---

## File Structure

```
mil_env/
├── candidatura_milanuncios.py    # Main script
├── .env                          # Configuration (do not version)
├── enviados.json                 # Sending history (auto-generated)
├── cv.pdf                        # Your curriculum (optional)
├── candidaturas.log              # Execution logs
└── GUIA_DIDACTICA.md             # This guide
```

---

## Configuration (.env)

Before running, copy `.env.example` to `.env` and fill in your data:

| Variable | Description | Example |
|----------|-------------|---------|
| `GMAIL_USER` | Your Gmail address | `user@gmail.com` |
| `GMAIL_APP_PASSWORD` | **Application password** of 16 characters (not your normal password) | `abcd efgh ijkl mnop` |
| `CANDIDATO_NOMBRE` | Your name for the email | `Rodrigo Caballero` |
| `CANDIDATO_TELEFONO` | Your phone (optional) | `+34 628861869` |
| `BUSQUEDA` | Search term on Milanuncios | `administrative` |
| `PROVINCIA` | Province (empty = all Spain) | `madrid` |
| `MAX_ANUNCIOS` | Maximum ads to process | `30` |
| `DELAY_ENTRE_PETICIONES` | Seconds of wait between requests | `3` |
| `MODO_PRUEBA` | `true` = only shows, doesn't send | `false` |
| `DIAS_ENTRE_REENVIOS` | Days before re-sending to same email | `30` |
| `LOG_LEVEL` | Logging level (INFO, DEBUG, WARNING) | `INFO` |

**⚠️ Important for Gmail:**
To use Gmail, you must enable 2-step verification and generate an **"application password"** in your Google Account security settings. Never use your normal password.

---

## Detailed Execution Flow

### 1. Initialization and Validation

On startup, the script:

1. Configures logging (console + `candidaturas.log` file)
2. Loads environment variables
3. Validates minimum configuration (GMAIL_USER, BUSQUEDA, etc.)
4. Generates a unique `SESSION_ID` to correlate logs

If validation fails, the script stops and shows errors.

### 2. Milanuncios Scraping

The script searches result pages successively until reaching `MAX_ANUNCIOS`:

```
Page 1 → Page 2 → Page 3 → ... → Page N
```

**How it works?**

- Builds the URL with your search and province
- Makes HTTP requests with random User-Agent (rotation)
- Analyzes HTML looking for ad containers
- Tested CSS selectors:
  - `article.ma-AdCard` (modern layout)
  - `article[class*='AdCard']` (variants)
  - `div.aditem-detail` (legacy layout)
  - `li.ma-AdCard` (another format)

- For each ad card:
  - Extracts title and URL
  - Visits the ad page (with random delay)
  - Extracts the contact email

### 3. Email Extraction

The extraction tries multiple methods in order:

1. **Search in all page text** - Uses regex to find `name@domain.com`, then filters generic domains
2. **`mailto:` attributes** - Searches for `<a href="mailto:...">` links
3. **`data-email` attributes** - Searches for `data-email="email@domain.com"`
4. **`data-contact` attributes** - Searches for `data-contact` with email

**Important improvement:** The script now calculates a "score" (0.0 to 1.0) for each email:
- +0.2 if the username has 3-20 letters
- -0.3 if it looks generic (info@, contacto@, etc.)
- -0.2 if it's a free domain (gmail.com, outlook.com)

The email with the best score is prioritized.

### 4. Filtering and Sending

Once ads are found:

1. **Load registry** - Reads `enviados.json` to know which emails were already contacted
2. **Filter by time** - `ya_contactado()` checks if it was less than `DIAS_REENVIO` (30 days by default)
3. **Sort by score** - Higher quality emails sent first
4. **Send application** - `enviar_candidatura()`:
   - Generates personalized subject and body
   - Attaches `cv.pdf` if it exists
   - If `MODO_PRUEBA=true`, only shows the email (doesn't send)
   - If `MODO_PRUEBA=false`, connects to Gmail SMTP and sends
   - Waits 5-10 seconds between sends

### 5. Registration and Summary

At the end:

- Each successful send is saved in `enviados.json` with:
  - `date` (ISO format)
  - `ad` title
  - complete `url`
- A summary is shown with:
  - Total ads processed
  - Candities sent
  - Omitted (recent duplicates)
  - Send failures

---

## Key Enhanced Features

### Automatic Retry (tenacity)

Web requests include automatic retries with exponential backoff:
- Attempt 1: immediate
- Attempt 2: after 4 seconds
- Attempt 3: after 8 seconds
- Maximum 3 attempts before failing

Handles intermittent network failures or temporary blocks.

### Header Rotation

Besides User-Agent, the script rotates:
- `Accept-Language` (different languages)
- `Accept-Encoding`
- `Referer` (various sites)

This makes the traffic harder to detect and block.

### Email Quality Score

The script doesn't just take the first found email. It evaluates each found email and prioritizes:
- Emails with "natural" usernames (e.g., `juan.perez@empresa.com`)
- Avoids generic support or human resources emails
- Penalizes free domains

### Robust Error Handling

- Try/except in all critical operations
- Structured logging with levels (INFO, WARNING, ERROR, DEBUG)
- Session IDs for correlating executions
- Send failures don't stop the complete process

---

## Test Mode vs Real Mode

| Mode | Behavior |
|------|----------|
| `MODO_PRUEBA=true` | The script shows which emails would be sent but **doesn't send them**. Ideal for testing configuration and scraping. |
| `MODO_PRUEBA=false` | **Actually sends** the applications. Requires valid GMAIL_USER and GMAIL_APP_PASSWORD. |

**Always start with `MODO_PRUEBA=true`** to verify that scraping and configuration work correctly.

---

## Troubleshooting

### Problem: "Gmail Authentication Error"
**Cause:** Incorrect application password or misconfigured GMAIL_USER.
**Solution:** Verify by generating a new application password in Google Account → Security → App passwords.

### Problem: "No job ads found with email"
**Cause:** Milanuncios changed its HTML or the search is too specific.
**Solution:**
- Try more broad search terms
- Run in `MODO_PRUEBA=true` mode to see what the scraper finds
- Review `candidaturas.log` for debugging

### Problem: "Script stops after few pages"
**Cause:** Milanuncios is blocking requests.
**Solution:**
- Increase `DELAY_ENTRE_PETICIONES` in `.env`
- Verify your IP doesn't have restrictions
- The script includes automatic retry for intermittent cases

### Problem: "Can I use an email other than Gmail?"
**Answer:** The script is optimized for Gmail with SMTP on port 587 + TLS. For other providers, adjustments in the `enviar_candidatura()` section would be needed.

---

## Advanced Customization

### Adding New CSS Selectors

If Milanuncios changes its design, you can add new selectors in the `scrape_anuncios()` function:

```python
tarjetas = (
    soup.select("article.ma-AdCard")
    or soup.select("article[class*='AdCard']")
    or soup.select("div.aditem-detail")
    or soup.select("li.ma-AdCard")
    or soup.select("div.job-listings > div")  # Your new selector
)
```

### Modifying the Email Template

Edit the `generar_correo()` function to change subject/body. You can add sector-specific personalization or experience.

### Changing the Score Threshold

In `extraer_email_anuncio()`, the `scor_email()` function determines which email to take. Modify the weights to adjust preference.

---

## Possible Future Improvements (Not Implemented in Current Version)

- Integration with Selenium/Playwright for JavaScript rendering
- Automatic CAPTCHA detection
- Sending to multiple recipients per ad
- Real-time statistics report
- Job offers APIs integration
- Graphical interface (GUI) with Tkinter or Web

---

## License

Open source script for personal use. Modify and distribute freely, but remember to respect Milanuncios terms and Gmail spam sending policies.

## Apéndice: Windows

1. Instala WSL2 con `wsl --install` y trabaja desde la distro Ubuntu.
2. Para sincronizar espejos desde PowerShell, define `GITLAB_TOKEN` o `GH_TOKEN` y ejecuta el `.ps1` correspondiente en `scripts/`.
3. Comprueba el resultado con `git status` y con `git ls-remote` en ambas plataformas.


## Apéndice: Android

1. Instala Termux desde F-Droid (no desde Google Play) y ejecuta `pkg update && pkg install git openssh`.
2. Clona el repositorio y entra en él: `git clone <url> && cd <repo>`.
3. Para sincronizar espejos desde el móvil, define `GITLAB_TOKEN` o `GH_TOKEN` y ejecuta `scripts/mirror-to-gitlab.termux.sh` o `scripts/mirror-to-github.termux.sh`.
4. Verifica con `git status`, `git ls-remote` y comprobando que los cambios aparecen en la otra plataforma.


## Apéndice: versión Windows (.NET)

1. Instala el SDK de .NET 10 y abre PowerShell en `dotnet/MirrorNet`.
2. Compila con `dotnet publish -c Release -r win-x64 --self-contained false`.
3. Define `GITLAB_TOKEN` o `GH_TOKEN` y ejecuta `MirrorNet.exe --to=gitlab` o `--to=github`.
4. El programa comprueba cada código de salida de `git` y avisa si falla algo.
