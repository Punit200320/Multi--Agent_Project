"""Safe actionable error messages; never return raw provider exception bodies."""
def describe_error(exc: Exception) -> str:
    name = type(exc).__name__
    if isinstance(exc, ModuleNotFoundError):
        import re
        module = getattr(exc, "name", None) or ""
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module):
            module = "unknown dependency"
        return f"Missing Python module: {module}. Run start-local.ps1 or install requirements.txt using the same Python interpreter as Uvicorn."
    msg = str(exc).lower()
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if name == "ModelProviderError":
        return str(exc)  # constructed from fixed hints by BaseModelProvider
    if "google api key is required" in msg:
        return "GOOGLE_API_KEY is missing. Set a valid key or use MOCK_LLM=true."
    if "groq api key is required" in msg:
        return "GROQ_API_KEY is missing. Set a valid key or use MOCK_LLM=true."
    if status in (401, 403) or any(x in msg for x in ("api key not valid", "invalid api key", "authentication", "permission denied", "unauthenticated")):
        return f"{name}: authentication or permission denied. Check API credentials/access."
    if status == 429 or any(x in msg for x in ("rate limit", "resource_exhausted", "quota")):
        return f"{name}: provider quota/rate limit reached. Wait or check quota."
    if status == 404 or "not found" in msg and "model" in msg:
        return f"{name}: model unavailable. Verify the model ID in .env."
    if status == 400 or "invalid_argument" in msg:
        return f"{name}: invalid model request or structured output. Check model compatibility."
    if "database is locked" in msg:
        return "Database is locked. Stop other backend processes and retry."
    if "readonly database" in msg or "unable to open database file" in msg:
        return "Database file is not writable. Check directory permissions."
    if "checkpoint" in msg or "msgpack" in msg:
        return f"{name}: checkpoint operation failed. Verify checkpoint settings and installed dependencies."
    if "validation" in name.lower() or "parser" in name.lower():
        return f"{name}: model returned invalid structured data. Retry or select a compatible model."
    if "timeout" in name.lower() or "timed out" in msg:
        return f"{name}: request timed out. Check network connectivity and retry."
    if "connection" in msg or "operationalerror" in name.lower():
        return f"{name}: database or provider connection failed. Verify network and configuration."
    return f"{name}: execution failed. See the server log for the stage and run ID."
