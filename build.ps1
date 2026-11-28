param(
    [ValidateSet("all", "portable", "installer")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

Stop-Process -Name smoothscroll -Force -ErrorAction SilentlyContinue

.\.venv\Scripts\python scripts\make_logo.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

.\.venv\Scripts\python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

.\.venv\Scripts\pyinstaller --clean --onefile --noconsole --name smoothscroll --icon assets\logo.ico --add-data "assets;assets" --paths src src/main.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if ($Target -in @("all", "portable")) {
    $stage = "build\portable"
    Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Path $stage | Out-Null
    Copy-Item "dist\smoothscroll.exe" "$stage\smoothscroll.exe"
    Copy-Item "LICENSE" "$stage\LICENSE"
    Set-Content -Path "$stage\portable.txt" -Value "Portable mode: stores config.json next to smoothscroll.exe."
    Compress-Archive -Path "$stage\*" -DestinationPath "dist\SmoothScroll-Portable.zip" -Force
}

if ($Target -in @("all", "installer")) {
    $iscc = @(
        "${env:LOCALAPPDATA}\Programs\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles}\Inno Setup 6\ISCC.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if (-not $iscc) {
        throw "Inno Setup 6 (ISCC.exe) not found."
    }
    & $iscc "installer\smoothscroll.iss"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
