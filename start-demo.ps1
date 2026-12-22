# Windows PowerShell: run from anywhere; uses isolated demo data, no API calls.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) { python -m venv .venv }
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install -r requirements-local.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }
# Optional local persistence. Core LangGraph remains usable if the wheel is unavailable.
& $python -m pip install langgraph-checkpoint-sqlite==3.2.0
if ($LASTEXITCODE -ne 0) { Write-Warning "SQLite checkpointer install failed. Temporary in-memory checkpoints will be used." }
$env:ENVIRONMENT = "development"
$env:MOCK_LLM = "true"
$env:DATABASE_URL = "sqlite:///./agentflow_demo.db"
$env:SQLITE_CHECKPOINT_PATH = "agentflow_demo_checkpoints.db"
$env:USE_POSTGRES_CHECKPOINTER = "false"
$env:QUEUE_BACKEND = "inline"
Write-Host "Demo mode, separate database. Register a demo account. Backend: http://127.0.0.1:8000"
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
