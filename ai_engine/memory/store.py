"""Persistent conversation memory, customer history, and semantic case retrieval."""

import json
import sqlite3
from pathlib import Path
from typing import Any

from ai_engine.configuration import Settings, get_settings
from ai_engine.rag.embeddings import EmbeddingProvider
from ai_engine.rag.pipeline import _cosine_similarity


class MemoryStore:
    """Manages short-term, conversation, and long-term customer memory."""

    def __init__(
        self,
        db_path: str | Path = ":memory:",
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self.db_path = str(db_path)
        self.embeddings = embedding_provider or EmbeddingProvider()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._init_tables()

    def _init_tables(self) -> None:
        cur = self._conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS customer_memory (
                customer_id TEXT PRIMARY KEY,
                preferences_json TEXT NOT NULL,
                history_json TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS past_cases (
                case_id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                summary TEXT NOT NULL,
                resolution TEXT NOT NULL,
                embedding_json TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def save_customer_profile(
        self,
        customer_id: str,
        preferences: dict[str, Any],
        history: list[dict[str, Any]],
    ) -> None:
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO customer_memory (customer_id, preferences_json, history_json)
            VALUES (?, ?, ?)
            ON CONFLICT(customer_id) DO UPDATE SET
                preferences_json = excluded.preferences_json,
                history_json = excluded.history_json
            """,
            (customer_id, json.dumps(preferences), json.dumps(history)),
        )
        self._conn.commit()

    def get_customer_profile(self, customer_id: str) -> dict[str, Any]:
        cur = self._conn.cursor()
        cur.execute(
            "SELECT preferences_json, history_json FROM customer_memory WHERE customer_id = ?",
            (customer_id,),
        )
        row = cur.fetchone()
        if not row:
            return {"preferences": {}, "history": []}
        return {
            "preferences": json.loads(row[0]),
            "history": json.loads(row[1]),
        }

    def record_case_resolution(
        self,
        case_id: str,
        customer_id: str,
        summary: str,
        resolution: str,
    ) -> None:
        vec = self.embeddings.embed_text(f"{summary} {resolution}")
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO past_cases (case_id, customer_id, summary, resolution, embedding_json)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(case_id) DO UPDATE SET
                summary = excluded.summary,
                resolution = excluded.resolution,
                embedding_json = excluded.embedding_json
            """,
            (case_id, customer_id, summary, resolution, json.dumps(vec)),
        )
        self._conn.commit()

    def search_similar_cases(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        cur = self._conn.cursor()
        cur.execute("SELECT case_id, customer_id, summary, resolution, embedding_json FROM past_cases")
        scored: list[tuple[float, dict[str, Any]]] = []
        rows = cur.fetchall()
        if not rows:
            return []
        query_vec = self.embeddings.embed_text(query)
        for case_id, customer_id, summary, resolution, emb_json in rows:
            emb = json.loads(emb_json)
            score = _cosine_similarity(query_vec, emb)
            scored.append(
                (
                    score,
                    {
                        "case_id": case_id,
                        "customer_id": customer_id,
                        "summary": summary,
                        "resolution": resolution,
                        "score": round(score, 4),
                    },
                )
            )
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:top_k]]


def get_checkpointer(settings: Settings | None = None) -> Any:
    """Return PostgreSQL checkpointer when configured, else in-memory MemorySaver."""
    cfg = settings or get_settings()
    if cfg.use_postgres_checkpointer:
        import psycopg
        from langgraph.checkpoint.postgres import PostgresSaver
        url = (cfg.database_url_unpooled or cfg.database_url).replace("postgresql+psycopg://", "postgresql://", 1)
        conn = psycopg.connect(url, autocommit=True, prepare_threshold=0)
        saver = PostgresSaver(conn)
        saver.setup()
        return saver
    if cfg.sqlite_checkpoint_path:
        from langgraph.checkpoint.sqlite import SqliteSaver
        return SqliteSaver(sqlite3.connect(cfg.sqlite_checkpoint_path, check_same_thread=False))
    from langgraph.checkpoint.memory import MemorySaver

    return MemorySaver()
