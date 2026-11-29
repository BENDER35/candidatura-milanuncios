# Spontaneous Applications — Milanuncios

[Español](README.md) · [English](README_EN.md) · [Bable/Asturianu](README_AST.md) · [Guía ES](GUIA_DIDACTICA.md) · [Guía EN](GUIA_DIDACTICA_EN.md) · [Guía AST](GUIA_DIDACTICA_AST.md)

> Documentación en castellán, inglés y bable/asturianu.

## Descripción

Python script that searches for job offers on Milanuncios, extracts contact emails from ads, and sends personalized spontaneous applications via Gmail.

## Ficheros principales

- `bin/Activate.ps1`
- `candidatura_milanuncios.py`


## Requisitos

- Git y un terminal con Bash (Linux, macOS o WSL).
- Python 3 o PowerShell, según el script.
- Permisos d’execución: `chmod +x *.sh`.

## Instalación

```bash
git clone https://github.com/BENDER35/candidatura-milanuncios.git
cd candidatura-milanuncios
chmod +x *.sh scripts/*.sh 2>/dev/null || true
```

## Usu

```bash
├── candidatura_milanuncios.py   # Main script
├── .env.example                 # Environment template
├── .env                         # Your configuration (DO NOT upload to Git)
├── cv.pdf                       # Your CV (optional, automatically attached)
├── requirements.txt             # Python dependencies
├── enviados.json                # Automatic sending record (created when running)
```

Usa siempres `--help` pa ver les opciones reales.

## Espeyu automáticu

Sincronización bidireccional GitHub ↔ GitLab con GitHub Actions y GitLab CI. Los tokens guárden(se) como secretos (`GITLAB_TOKEN` en GitHub, `GH_TOKEN` en GitLab).

- GitHub: `BENDER35/candidatura-milanuncios`
- GitLab: `BENDER_5000/candidatura-milanuncios`

Pa forzar una sincronización manual, executa `scripts/mirror-to-gitlab.sh` o `scripts/mirror-to-github.sh`.

## Llicencia

Mira el ficheru `LICENSE` del repositoriu.
