$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "frontend")
npm ci
if ($LASTEXITCODE -ne 0) { throw "npm installation failed." }
$env:VITE_API_BASE_URL = ""
npm run dev -- --host 127.0.0.1
