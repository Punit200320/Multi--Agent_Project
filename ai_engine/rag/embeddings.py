"""Gemini embedding provider with deterministic mock fallback."""

import hashlib
import math

from ai_engine.configuration import Settings, get_settings


class EmbeddingProvider:
    """Generates text embeddings via Google Gemini or deterministic mock."""

    def __init__(self, settings: Settings | None = None, dim: int = 64) -> None:
        self.settings = settings or get_settings()
        self.dim = dim
        self.mock_mode = self.settings.mock_llm or not bool(self.settings.google_api_key.strip())

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        if self.mock_mode:
            return self._mock_embed(text)
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        client = GoogleGenerativeAIEmbeddings(
            model=self.settings.gemini_embedding_model,
            google_api_key=self.settings.google_api_key,
        )
        return client.embed_query(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of documents."""
        if self.mock_mode:
            return [self._mock_embed(t) for t in texts]
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        client = GoogleGenerativeAIEmbeddings(
            model=self.settings.gemini_embedding_model,
            google_api_key=self.settings.google_api_key,
        )
        return client.embed_documents(texts)

    def _mock_embed(self, text: str) -> list[float]:
        """Deterministic normalized bag-of-words hash embedding for local testing."""
        vec = [0.0] * self.dim
        tokens = text.lower().split()
        if not tokens:
            vec[0] = 1.0
            return vec
        for tok in tokens:
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % self.dim
            sign = 1.0 if (digest[2] % 2 == 0) else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]
