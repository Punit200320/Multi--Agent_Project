# AgentFlow AI repair v2
## Findings
The attached archive does not include the user's actual runtime .env, local database, or exception trace. Therefore the exact cause of the three existing failed runs cannot be proven. The original earlier archive did specify live AI and PostgreSQL; it may have been reused locally. Existing secrets were not used.
- The processing bridge caught every exception and returned a generic message without logging it. Fixed with safe stage-specific diagnostics and error events.
- The bridge forcibly enabled PostgreSQL checkpointing even when explicitly disabled. It now respects the setting and uses local SQLite by default; Render explicitly enables shared checkpoints.
- Response and review exceptions escaped the graph, losing earlier agent events. They now terminate in FAILED while retaining the trace.
- A graph-reported failure previously marked its background job as COMPLETED. Fixed.
- Groq GPT-OSS structured output explicitly uses supported JSON schema mode; model output is validated. Live provider behavior is not verified with actual keys.
- Empty retrieval stores no longer require embedding API calls; missing credentials, rate limits, provider failures and database failures receive actionable diagnostics.
- UI exposes failure reason, mode, key presence, queue/checkpoint settings, and refreshes status automatically.
- Added isolated Windows demo startup scripts and explicit provider check CLI. Existing user databases are not deleted or modified.
## Verification
- 19 backend tests passed, including five representative cases, failure and retry, human-review resume, and preserved error events.
- 3 frontend tests passed; production TypeScript/Vite build succeeded (bundle-size warning).
- HTTP through the real Vite proxy and Uvicorn with a file-backed SQLite database and checkpoint saver: login COMPLETED, billing refund AWAITING_REVIEW, simple billing COMPLETED, combined premium/technical/refund AWAITING_REVIEW.
- Missing-key live configuration reproduced locally and gave clear diagnostics without making external requests.
- Mock provider checks passed.
- No live provider credentials or hosted PostgreSQL used; no browser-based visual E2E or Windows PowerShell runtime available. Optional cloud queues and deployment remain unverified. Tests include simulated responses only, not real payments or account actions.
