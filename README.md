# SmoothScroll

A free, open-source Windows alternative to SmoothScroll. It intercepts discrete mouse wheel notches globally and interpolates them into smooth, high-frequency scrolling across browsers, editors, and desktop apps.

## Features

- **Smooth wheel physics:** Exponential easing at up to 240 Hz with exact scroll-distance conservation (vertical & horizontal).
- **Modern GUI & Tray:** Dark/light themes, live **Smoothness**, **Scroll speed**, and **Refresh rate** sliders, plus an in-app **Try it out** preview.
- **Launch at startup:** Optional Windows startup toggle (`--minimized` to system tray).
- **Installer or Portable:** Available as a Windows Setup Wizard (`SmoothScrollSetup.exe`) or standalone portable app (`SmoothScroll-Portable.zip`).

## Download

Grab the latest `SmoothScrollSetup.exe`, `SmoothScroll-Portable.zip`, or `smoothscroll.exe` from the **Releases** page.

- **Installed mode:** Saves settings to `%APPDATA%\SmoothScroll\config.json`.
- **Portable mode:** Keeps `config.json` next to `smoothscroll.exe` when `portable.txt` is present (or pass `--portable`).

## Setup (From Source)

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

## Releases (GitHub Actions)

Pushing a version tag (e.g. `git tag v1.0.0 && git push origin v1.0.0`) automatically builds and attaches `SmoothScrollSetup.exe`, `SmoothScroll-Portable.zip`, and `smoothscroll.exe` to a GitHub Release.
