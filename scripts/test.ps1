$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"

Push-Location (Join-Path $root "backend")
try {
    & $py -m ruff check .
    & $py -m pytest
} finally {
    Pop-Location
}

Push-Location (Join-Path $root "frontend")
try {
    npm run lint
    npm run typecheck
    npm run test
} finally {
    Pop-Location
}
