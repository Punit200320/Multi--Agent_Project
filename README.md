# AgentFlow AI — repaired edition
Multi-agent support operations console using FastAPI, React, LangGraph, Gemini and Groq GPT-OSS.

## Quick start (no API keys, no Docker)
Use Python 3.12 and Node.js 20+. Extract the archive. Open two terminals in the extracted Multiagent folder.

Terminal 1 (Windows PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn backend.main:app --reload --port 8000
```
Terminal 2:
```powershell
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173. Register as a customer, create a ticket, use **Try an example**, and click **Run AI**. The default mock mode is explicitly labeled and runs the real LangGraph with simulated model outputs. SQLite is used locally; no database installation is required.

Linux/macOS: activate with `source .venv/bin/activate` and use `cp .env.example .env`.

## Staff reviews
Register a separate account. From a trusted terminal in the project root run:
```bash
python -m backend.create_admin reviewer@example.com
```
Replace the address with the registered user. Sign out and sign back in as that user. The Reviews page shows pending requests and links to the actual draft and trace. Public registration can no longer self-assign staff roles.

## Enable actual AI
Rotate credentials from the original archive and generate new keys. Edit the root .env:
```dotenv
MOCK_LLM=false
GOOGLE_API_KEY=your_new_key
GROQ_API_KEY=your_new_key
GEMINI_MODEL_PRIMARY=gemini-3.8-flash
GROQ_MODEL_PRIMARY=openai/gpt-oss-20b
```
Confirm model availability and free quotas in provider dashboards. Restart the backend. Missing keys are now treated as configuration failures rather than silently pretending to use live AI. Do not commit .env. Database documents indexed with mock embeddings should be deleted and re-uploaded after switching to live embeddings.

## Database and deployment
- Local SQLite supports local ticket storage, vector records, and checkpoint persistence. The portable RAG store uses SQL-backed JSON vectors with cosine similarity, not a native pgvector index.
- Deploy root on Render using Dockerfile/render.yaml (free plan, initially MOCK_LLM=true and QUEUE_BACKEND=inline). Set DATABASE_URL to a Neon connection string, JWT_SECRET_KEY to a long random secret, and CORS_ORIGINS to a JSON array containing the actual Vercel origin. PostgreSQL URLs are normalized for psycopg. The graph uses a PostgreSQL checkpoint saver when PostgreSQL is configured.
- Deploy frontend/ on Vercel using the Vite framework and set VITE_API_BASE_URL to the actual Render URL. No secrets in frontend env.
- Enable real AI only after both keys are configured. Free-tier quotas and Render cold starts apply.
- Optional local Celery worker: set QUEUE_BACKEND=celery and REDIS_URL, then start `python -m celery -A backend.queue.worker:app worker --pool=solo --loglevel=INFO`. Use inline mode on one local process for easiest human review; separate workers need a shared checkpoint database.
- Optional QStash adapter: configure PUBLIC_BASE_URL, QSTASH_TOKEN and INTERNAL_JOB_SECRET. It forwards the shared secret to the job endpoint. Provider-signed webhook verification and cloud delivery have not been verified; leave inline mode enabled for this release.
- Long-term customer profiles remain an experimental SQLite memory module; durable workflow state and document retrieval are separate.

## Tests
```bash
python -m pytest -q
cd frontend
npm test
npm run build
```
See REPAIR_NOTES.md for validation scope. Actual Gemini/Groq credentials, hosted Postgres and cloud deployment are not included.

## Windows: safe demo recovery (recommended after FAILED tickets)
Extract into a new folder. Stop the old backend and frontend first. Open two PowerShell terminals in the extracted Multiagent folder:
```powershell
powershell -ExecutionPolicy Bypass -File .\start-demo.ps1
```
```powershell
powershell -ExecutionPolicy Bypass -File .\start-frontend.ps1
```
Open http://127.0.0.1:5173, log out if needed, register a demo account, create a ticket and Run AI. These scripts explicitly override configuration only for the demo process and use separate demo database/checkpoint files, leaving previous data untouched. Demo is simulated, not live AI. For existing ticket data, configure your original database URL and mode in .env, then launch the backend normally as above and retry the failed ticket. Do not overwrite or delete the old database. With Neon, explicitly set USE_POSTGRES_CHECKPOINTER=true for shared durable checkpoints; with false, checkpointing stays local.

Settings now shows whether the expected API credentials are present (not a live connectivity test). Every new failed run shows its stage/reason. To diagnose actual provider connectivity, run `python -m backend.check_ai` in live mode with keys; this makes small real model calls.

## V3: repair the missing checkpoint module on Windows
Use Python 3.12. Stop old servers. If you want to keep your existing tickets, copy your previous root .env (and SQLite database file, if using local SQLite) into the newly extracted folder. Copy existing checkpoint database only if you need to resume existing paused runs. Keep backups; never overwrite an existing database with an unrelated one. Never copy old .venv or node_modules.

Run from the new root:
```powershell
powershell -ExecutionPolicy Bypass -File .\start-local.ps1
```
This installs the local requirements into this project's .venv, attempts the optional SQLite checkpoint package, verifies the same interpreter, preserves DATABASE_URL and MOCK_LLM from your existing configuration, and forces local inline execution. If .env is absent, a demo .env is created.
For the other terminal:
```powershell
powershell -ExecutionPolicy Bypass -File .\start-frontend.ps1
```
Local missing SQLite checkpoint imports use the built-in LangGraph in-memory saver, with a visible warning. This temporary mode keeps ticket records in your configured database but does not retain paused graph state after restart. Production or distributed queue mode must use durable checkpointing. The local script selects local checkpoints rather than any configured shared PostgreSQL checkpoint database.
Legacy Gemini 2.0/2.5 model settings automatically map to newer model IDs (primary gemini-3.8-flash, fallback gemini-3.5-flash-lite); your .env is not overwritten. Actual availability and quota depend on your account. To check live provider requests use the same interpreter:
```powershell
.\.venv\Scripts\python.exe -m backend.check_ai
```
