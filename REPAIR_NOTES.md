# Repair and validation notes

## Changes
- Rebuilt dashboard, ticket filters, reusable example requests, run-history selector, clickable workflow nodes, execution timeline, review and knowledge panels.
- Corrected customer analytics access, staff role escalation through registration, pending review transitions, API proxy, error states, document parsing and persistent retrieval.
- Enabled local no-key mock workflow, durable workflow checkpoints and optional PostgreSQL deployment; removed exposed credentials and generated data.
- The mock provider is deterministic; it does not make external AI calls. Real mode needs valid Gemini and Groq credentials.
- SQL-backed vector search is portable but is not native pgvector. Optional queue/cloud integrations and experimental customer-profile memory need further integration testing.

## Validation performed
- Backend regression suite: 17 tests.
- Frontend Vitest suite: 3 tests.
- TypeScript and Vite production build: success; bundle size warning remains.
- Real local HTTP smoke test through Vite proxy: health, registration, scoped analytics, ticket submission, LangGraph processing, run history, document upload and search succeeded in mock mode.
- Browser screenshots and full visual E2E were not verified because the browser executable was unavailable in the execution environment.
- No actual provider keys, hosted database or cloud deployment was tested. Rotate credentials packaged in the original archive.
