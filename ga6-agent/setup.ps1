$ErrorActionPreference = 'Stop'

$python = Get-Command py -ErrorAction SilentlyContinue
if ($python) { py -3 -m venv .venv } else { python -m venv .venv }

$venvPython = Join-Path $PWD '.venv\Scripts\python.exe'
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r requirements.txt
& $venvPython -m playwright install chromium

if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }

Write-Host 'Setup complete. Edit .env, set GITHUB_TOKEN, then run .\start.ps1.' -ForegroundColor Green
