# Windows PowerShell: run from anywhere; uses isolated demo data, no API calls.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) { python -m venv .venv }
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }
$env:ENVIRONMENT = "development"
$env:MOCK_LLM = "true"
$env:DATABASE_URL = "sqlite:///./agentflow_demo.db"
$env:SQLITE_CHECKPOINT_PATH = "agentflow_demo_checkpoints.db"
$env:USE_POSTGRES_CHECKPOINTER = "false"
$env:QUEUE_BACKEND = "inline"
Write-Host "Demo mode, separate database. Register a demo account. Backend: http://127.0.0.1:8000"
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
