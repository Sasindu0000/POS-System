$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    try { py -3.11 -m venv .venv }
    catch { python -m venv .venv }
}

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r backend/requirements.txt

Write-Host ""
Write-Host "Starting PartyDecor POS..."
Write-Host "Open http://127.0.0.1:8080 in your browser."
Write-Host "Local demo login: admin@partydecor.lk / Party@123"
Write-Host "Press Ctrl+C to stop."
& $python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8080
