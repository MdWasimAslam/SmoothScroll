# SmoothScroll

Free, open-source smooth mouse wheel utility for Windows.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

## Run & Test

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python src\main.py
```

## Build

```powershell
# Build both portable zip and Windows installer
.\build.ps1

# Build portable variant only (dist\SmoothScroll-Portable.zip)
.\build.ps1 -Target portable

# Build Windows installer only (dist\SmoothScrollSetup.exe)
.\build.ps1 -Target installer
```

- **Portable mode:** keeps `config.json` next to `smoothscroll.exe` when `portable.txt` is present (or pass `--portable`).
- **Installed mode:** stores `config.json` in `%APPDATA%\SmoothScroll\config.json` and supports **Launch at Windows startup**.
