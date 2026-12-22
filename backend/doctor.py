"""Inspect local runtime and checkpoint dependency without sending data to AI providers."""
import sys
from importlib import import_module
from ai_engine.configuration import get_settings
from ai_engine.diagnostics import describe_error
from ai_engine.memory.store import get_checkpointer, checkpoint_info

def main():
    cfg = get_settings()
    print("Python:", sys.executable)
    print("AI mode:", "mock" if cfg.mock_llm else "live")
    print("Gemini primary / fallback:", cfg.gemini_model_primary, cfg.gemini_model_fallback)
    print("Groq:", cfg.groq_model_primary)
    for mod in ("langgraph.graph", "fastapi", "sqlalchemy", "langchain_google_genai", "langchain_groq", "uvicorn"):
        try:
            import_module(mod)
        except ImportError as exc:
            print(describe_error(exc))
            return 1
    if not cfg.mock_llm and (not cfg.google_api_key.strip() or not cfg.groq_api_key.strip()):
        print("Live configuration missing GOOGLE_API_KEY or GROQ_API_KEY; use existing valid credentials, or select demo mode.")
        return 1
    if not cfg.use_postgres_checkpointer:
        # Use a temporary SQLite file rather than touch user checkpoints.
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            result = get_checkpointer(cfg.model_copy(update={"sqlite_checkpoint_path": str(Path(tmp) / "doctor.db")}))
            # Release SQLite connection before cleaning up, including Windows.
            conn = getattr(result, "conn", None)
            if conn is not None:
                conn.close()
            info = checkpoint_info()
            print("Checkpoint:", info["checkpoint"])
            if info["checkpoint_warning"]:
                print("WARNING:", info["checkpoint_warning"])
    else:
        try:
            import_module("langgraph.checkpoint.postgres")
            print("PostgreSQL checkpointer installed (database connection not tested).")
        except ImportError as exc:
            print(describe_error(exc))
            return 1
    print("Preflight OK. For real model requests run python -m backend.check_ai.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
