param(
    [switch]$ResetDb
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"

Push-Location (Join-Path $root "backend")
try {
    if ($ResetDb) {
        if (Test-Path ".\data\opportunityos.db") {
            Remove-Item -Force ".\data\opportunityos.db*"
        }
    }
    & $py -m alembic upgrade head
    & $py -m app.seed
} finally {
    Pop-Location
}
