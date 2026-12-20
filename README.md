# Spontaneous Applications — Milanuncios

Python script that searches for job offers on Milanuncios, extracts contact emails from ads, and sends personalized spontaneous applications via Gmail.

---

## Project Structure

```
sc_mil_emp/
├── candidatura_milanuncios.py   # Main script
├── .env.example                 # Environment template
├── .env                         # Your configuration (DO NOT upload to Git)
├── cv.pdf                       # Your CV (optional, automatically attached)
├── requirements.txt             # Python dependencies
├── enviados.json                # Automatic sending record (created when running)
└── candidaturas.log             # Execution log (created when running)
```

---

## Installation

```bash
# 1. Install dependencies
python3 -m pip install -r requirements.txt

# 2. Copy and configure the environment file
cp .env.example .env
nano .env   # or any text editor
```

---

## `.env` Configuration

| Variable | Description | Example |
|---|---|---|
| `GMAIL_USER` | Your Gmail address | `tucorreo@gmail.com` |
| `GMAIL_APP_PASSWORD` | 16-digit application password | `abcd efgh ijkl mnop` |
| `CANDIDATO_NOMBRE` | Your full name | `Ana García López` |
| `CANDIDATO_TELEFONO` | Your contact phone | `+34 600 123 456` |
| `BUSQUEDA` | Search term | `administrative`, `kitchen`, `informatics` |
| `PROVINCIA` | Province to filter (empty = whole Spain) | `madrid`, `barcelona` |
| `MAX_ANUNCIOS` | Limit of ads to process | `30` |
| `DELAY_ENTRE_PETICIONES` | Seconds between web requests | `3` |
| `MODO_PRUEBA` | `true` = doesn't send, just shows | `true` / `false` |
| `DIAS_ENTRE_REENVIOS` | Days before contacting same email again | `30` |

### ⚠️ How to Get Gmail Application Password

1. Go to your [Google Account](https://myaccount.google.com/)
2. **Security** → **2-Step Verification** → Enable if not already active
3. Find **Application Passwords**
4. Create a new password (choose "Other" and name it "Applications")
5. Copy the 16 characters to `GMAIL_APP_PASSWORD` in `.env`

---

## Usage

```bash
# Test mode (recommended first) — only shows, doesn't send
python3 candidatura_milanuncios.py

# When ready, change MODO_PRUEBA=false in .env and run again
python3 candidatura_milanuncios.py
```

---

## Internal Workflow

```
┌─────────────────────────────────────────────────────────┐
│  1. Read configuration from .env                        │
│  2. Search job ads on Milanuncios (with pagination)     │
│  3. Visit each ad and extract contact email             │
│  4. Filter already-contacted emails (enviados.json)     │
│  5. Send personalized application via SMTP+TLS          │
│  6. Record each successful send in enviados.json        │
│  7. Save complete log in candidaturas.log              │
└─────────────────────────────────────────────────────────┘
```

---

## Important Notes

- **CV**: Place your CV as `cv.pdf` in the same folder. It will be automatically attached.
- **No duplicates**: The script saves contacted emails in `enviados.json` and won't re-contact them until the time configured in `DIAS_ENTRE_REENVIOS` has passed.
- **Gmail limits**: Gmail allows ~500 emails/day via SMTP. Don't abuse this.
- **Delays**: The script waits between web requests to avoid overloading Milanuncios.
- **GDPR**: Only sends to emails voluntarily published by advertisers looking for candidates.

---

## Customizing the Email Template

Edit the `generar_correo()` function in `candidatura_milanuncios.py` to adapt the text to your professional profile.

## Uso en Windows

- **WSL2 (recomendado):** `wsl --install`, después abre Ubuntu y ejecuta los scripts `.sh` como en Linux.
- **PowerShell nativo:** los scripts de espejo tienen versión `.ps1` en `scripts/`:

```powershell
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\scripts\mirror-to-gitlab.ps1
$env:GH_TOKEN = "tu-token-de-github"
.\scripts\mirror-to-github.ps1
```

- Si el script principal solo existe en Bash, ejecútalo desde WSL o Git Bash.


## Uso en Android

- **Termux (recomendado):** instala Termux desde F-Droid y ejecuta `pkg update && pkg install git openssh`; después clona el repositorio con `git clone <url>`.
- **Scripts de espejo para Termux:** están en `scripts/` con el sufijo `.termux.sh`:

```bash
export GITLAB_TOKEN="tu-token-de-gitlab"
./scripts/mirror-to-gitlab.termux.sh
export GH_TOKEN="tu-token-de-github"
./scripts/mirror-to-github.termux.sh
```

- Los scripts `.sh` originales también funcionan en Termux. Si alguna herramienta requiere escritorio, usa `proot-distro install ubuntu`.


## Versión Windows (.NET)

El espejo también está implementado en C#/.NET 10 en `dotnet/MirrorNet`:

```powershell
cd dotnet\MirrorNet
dotnet publish -c Release -r win-x64 --self-contained false
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=gitlab
$env:GH_TOKEN = "tu-token-de-github"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=github
```

Los repositorios de destino ya vienen configurados en `mirror.json`; también puedes indicarlos con `--repo=owner/name.git`.

<!-- PLATAFORMAS:INICIO -->
## Plataformas: Windows · Android (APK) · Termux y espejo GitHub <-> GitLab

| Plataforma | Versión en este repo | Uso |
|---|---|---|
| Linux | Programa principal del repo (`candidatura_milanuncios.py`) | Ejecuta el programa como indica el README principal |
| Windows | `windows/candidatura-milanuncios.cmd` / `windows/candidatura-milanuncios.ps1` | `powershell -ExecutionPolicy Bypass -File windows\candidatura-milanuncios.ps1 --list` · `windows\candidatura-milanuncios.cmd` |
| Android (APK) | `android/candidatura-milanuncios.apk` (WebView + puente a Termux) | Instala el APK y pulsa «Ejecutar en Termux» (requiere Termux de F-Droid) |
| Termux | `termux/candidatura-milanuncios.sh` | `bash termux/candidatura-milanuncios.sh --install` · `bash termux/candidatura-milanuncios.sh --list` · `bash termux/candidatura-milanuncios.sh --run 1` |

- **Espejo bidireccional automático:** GitHub: https://github.com/BENDER35/candidatura-milanuncios · GitLab: https://gitlab.com/BENDER_5000/candidatura-milanuncios
- GitLab → GitHub: *push mirror* nativo de GitLab (Settings → Repository → Mirroring) + respaldo `mirror-pull-gitlab.yml`.
- GitHub → GitLab: workflow `mirror-to-gitlab.yml` + `scripts/mirror.sh --to gitlab` (sin `--force`; si diverge, avisa).
- Verificar sin escribir: `bash scripts/mirror.sh --to gitlab --verify` y `bash scripts/mirror.sh --to github --verify`.
- Detalle completo y comandos de compilación: [`PLATAFORMAS.md`](PLATAFORMAS.md).
<!-- PLATAFORMAS:FIN -->

---

## Versión para Linux de bajos recursos / equipos antiguos (release aparte)

Se publica una release separada **`v2026.12.20-lowres`** pensada para equipos con pocos recursos o hardware antiguo.

### Artefactos (según el proyecto)
- `*-linux-portable.zip` / `.tar.gz`: paquete portable para Linux (scripts/JAR/binarios incluidos cuando aplica).
- `*_all.deb` / `*_amd64.deb`: paquete Debian/Ubuntu.
- `*-windows-x64.zip`: ejecutable/paquete para Windows x64 (cuando aplica).
- `*-linux-x64.zip`, `*-linux-arm64.zip`, `*-linux-armhf.zip`: binarios Linux (cuando aplica).
- `*.jar`: ejecutable Java (requiere JRE 8+), opción ligera para equipos antiguos.

### Recomendaciones para equipos antiguos / bajos recursos
- Preferir el binario/script/ JAR más simple (menor RAM/CPU).
- En Linux usar `.deb` o el paquete portable `.tar.gz`.
- Evitar modos con historial completo o ejecución paralela masiva; usar opciones de límite cuando existan.
- No requiere GPU ni servicios en segundo plano.
