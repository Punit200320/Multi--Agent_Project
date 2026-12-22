# Preserve the configured .env and ticket database; run a single local backend.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created safe demo .env. Add keys and change MOCK_LLM=false for live AI."
}
if (!(Test-Path ".venv\Scripts\python.exe")) { python -m venv .venv }
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install -r requirements-local.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed. Use Python 3.12." }
# Optional local persistence. Core LangGraph remains usable if the wheel is unavailable.
& $python -m pip install langgraph-checkpoint-sqlite==3.2.0
if ($LASTEXITCODE -ne 0) { Write-Warning "SQLite checkpointer install failed. Temporary in-memory checkpoints will be used." }
# Run local checkpointing and queue; keep the existing DATABASE_URL and MOCK_LLM.
$env:ENVIRONMENT = "development"
$env:QUEUE_BACKEND = "inline"
$env:USE_POSTGRES_CHECKPOINTER = "false"
$env:ALLOW_LOCAL_CHECKPOINT_FALLBACK = "true"
& $python -m backend.doctor
if ($LASTEXITCODE -ne 0) { throw "Backend preflight failed. Read the diagnostics above." }
Write-Host "Starting backend with the same interpreter. Local checkpoint mode, existing ticket DB unchanged."
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
