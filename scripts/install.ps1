$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
  python -m container_platform install @args
  exit $LASTEXITCODE
} finally { Pop-Location }
