"""Complete RAG pipeline with PDF/TXT loading, chunking, pgvector/in-memory storage, and ownership checks."""

import math
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from ai_engine.configuration import Settings, get_settings
from ai_engine.rag.embeddings import EmbeddingProvider
from ai_engine.schemas.models import Citation, DocumentMetadata


@dataclass
class _StoredChunk:
    document_id: str
    title: str
    owner_id: str
    source_type: str
    chunk_index: int
    text: str
    embedding: list[float]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a)) or 1.0
    norm_b = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (norm_a * norm_b)


class RAGPipeline:
    """Document ingestion, chunking, vector search, and ownership-aware retrieval."""

    def __init__(
        self,
        settings: Settings | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> None:
        self.settings = settings or get_settings()
        self.embeddings = embedding_provider or EmbeddingProvider(self.settings)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._chunks: list[_StoredChunk] = []
        self._documents: dict[str, DocumentMetadata] = {}
        self._engine = None
        if self.settings.persist_rag:
            from sqlalchemy import create_engine, MetaData, Table, Column, String, Integer, Text, JSON
            url = self.settings.database_url
            if url.startswith(("postgresql://", "postgres://")):
                url = "postgresql+psycopg://" + url.split("://", 1)[1]
            self._engine = create_engine(url, pool_pre_ping=True)
            metadata = MetaData()
            self._table = Table("rag_vectors", metadata,
                Column("document_id", String(128), primary_key=True),
                Column("chunk_index", Integer, primary_key=True),
                Column("title", Text, nullable=False),
                Column("owner_id", String(128), index=True, nullable=False),
                Column("source_type", String(16), nullable=False),
                Column("text", Text, nullable=False),
                Column("embedding", JSON, nullable=False))
            metadata.create_all(self._engine)

    def _rows(self, owner_id: str):
        if self._engine is None:
            return [c for c in self._chunks if c.owner_id in (owner_id, "public")]
        from sqlalchemy import select
        with self._engine.connect() as conn:
            rows = conn.execute(select(self._table).where(self._table.c.owner_id.in_([owner_id, "public"]))).mappings()
            return [_StoredChunk(**dict(r)) for r in rows]

    def extract_text(self, file_path: str | Path) -> tuple[str, str]:
        """Extract text from a PDF or TXT file. Returns (text, source_type)."""
        path = Path(file_path)
        suffix = path.suffix.lower()
        if suffix == ".txt":
            return path.read_text(encoding="utf-8"), "txt"
        if suffix == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages), "pdf"
        raise ValueError(f"Unsupported file type: {suffix}. Only .pdf and .txt are supported.")

    def chunk_text(self, text: str) -> list[str]:
        """Split text into overlapping character chunks."""
        cleaned = " ".join(text.split())
        if not cleaned:
            return []
        chunks: list[str] = []
        start = 0
        step = max(1, self.chunk_size - self.chunk_overlap)
        while start < len(cleaned):
            chunks.append(cleaned[start : start + self.chunk_size])
            start += step
        return chunks

    def ingest_text(
        self,
        text: str,
        title: str,
        owner_id: str,
        source_type: str = "txt",
        document_id: str | None = None,
    ) -> DocumentMetadata:
        """Ingest raw text into the vector store."""
        doc_id = document_id or str(uuid4())
        # Remove existing chunks if re-indexing
        if any(c.document_id == doc_id and c.owner_id != owner_id for c in self._chunks):
            raise PermissionError("Document belongs to another user.")
        self._chunks = [c for c in self._chunks if c.document_id != doc_id]

        chunks = self.chunk_text(text)
        vectors = self.embeddings.embed_documents(chunks) if chunks else []
        for idx, (chunk_text, vec) in enumerate(zip(chunks, vectors)):
            self._chunks.append(
                _StoredChunk(
                    document_id=doc_id,
                    title=title,
                    owner_id=owner_id,
                    source_type=source_type,
                    chunk_index=idx,
                    text=chunk_text,
                    embedding=vec,
                )
            )

        if self._engine is not None:
            from dataclasses import asdict
            from sqlalchemy import select, delete
            with self._engine.begin() as conn:
                previous = conn.execute(select(self._table.c.owner_id).where(self._table.c.document_id == doc_id)).first()
                if previous and previous[0] != owner_id:
                    raise PermissionError("Document belongs to another user.")
                conn.execute(delete(self._table).where(self._table.c.document_id == doc_id))
                rows = [asdict(c) for c in self._chunks if c.document_id == doc_id]
                if rows: conn.execute(self._table.insert(), rows)
            self._chunks = []
        meta = DocumentMetadata(
            document_id=doc_id,
            title=title,
            owner_id=owner_id,
            source_type=source_type,  # type: ignore[arg-type]
        )
        self._documents[doc_id] = meta
        return meta

    def ingest_file(
        self,
        file_path: str | Path,
        owner_id: str,
        title: str | None = None,
        document_id: str | None = None,
    ) -> DocumentMetadata:
        """Load a PDF or TXT file and ingest it."""
        path = Path(file_path)
        text, source_type = self.extract_text(path)
        return self.ingest_text(
            text=text,
            title=title or path.name,
            owner_id=owner_id,
            source_type=source_type,
            document_id=document_id,
        )

    def delete_document(self, document_id: str, owner_id: str) -> bool:
        """Delete a document if owned by owner_id."""
        if self._engine is not None:
            from sqlalchemy import delete
            with self._engine.begin() as conn:
                result = conn.execute(delete(self._table).where(self._table.c.document_id == document_id, self._table.c.owner_id == owner_id))
                return bool(result.rowcount)
        meta = self._documents.get(document_id)
        if meta is None or meta.owner_id != owner_id:
            return False
        self._chunks = [c for c in self._chunks if c.document_id != document_id]
        del self._documents[document_id]
        return True

    def search(
        self,
        query: str,
        owner_id: str,
        top_k: int = 5,
    ) -> list[Citation]:
        """Cosine similarity search respecting document ownership (owner_id or 'public')."""
        rows = self._rows(owner_id)
        if not rows:
            return []
        query_vec = self.embeddings.embed_text(query)
        scored: list[tuple[float, _StoredChunk]] = []
        for chunk in rows:
            if len(chunk.embedding) != len(query_vec):
                continue
            if chunk.owner_id != owner_id and chunk.owner_id != "public":
                continue
            score = _cosine_similarity(query_vec, chunk.embedding)
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            Citation(
                document_id=chunk.document_id,
                title=chunk.title,
                chunk_index=chunk.chunk_index,
                snippet=chunk.text,
                score=round(score, 4),
                owner_id=chunk.owner_id,
            )
            for score, chunk in scored[:top_k]
        ]
