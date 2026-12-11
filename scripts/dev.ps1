$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..."
$backendProc = Start-Process -FilePath $py -ArgumentList "-m uvicorn app.main:app --reload --port 8000" -WorkingDirectory (Join-Path $root "backend") -PassThru

Write-Host "Starting Next.js frontend on http://localhost:3000 ..."
try {
    Push-Location (Join-Path $root "frontend")
    npm run dev
} finally {
    Pop-Location
    if ($backendProc -and !$backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force
    }
}
