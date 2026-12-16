$ErrorActionPreference = 'Stop'
$venvPython = Join-Path $PWD '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) { throw 'Virtual environment not found. Run .\setup.ps1 first.' }
& $venvPython ga6_agent.py
