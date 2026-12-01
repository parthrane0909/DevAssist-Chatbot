"""Session-scoped retrieval: query embedding → top-k FAISS search → chunks."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings
from app.repositories.document_repository import DocumentRepository
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService


@dataclass(frozen=True)
class RetrievedChunk:
    """A relevance-ranked chunk with its source metadata."""

    chunk_id: str
    document_id: str
    session_id: str
    chunk_index: int
    filename: str
    text: str
    score: float


class RetrievalService:
    """Retrieve at most ``TOP_K`` chunks from the caller's own session only."""

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        vector_service: VectorService,
        document_repository: DocumentRepository,
    ) -> None:
        self.settings = settings
        self.embedding_service = embedding_service
        self.vector_service = vector_service
        self.document_repository = document_repository

    def retrieve(self, session_id: str, query: str) -> list[RetrievedChunk]:
        """Return relevant chunks for ``query`` (empty list when the session
        has no documents — the caller then proceeds without RAG context)."""
        if not self.document_repository.has_documents(session_id):
            return []

        query_vector = self.embedding_service.embed_query(query)
        hits = self.vector_service.search(session_id, query_vector, self.settings.top_k)

        results: list[RetrievedChunk] = []
        for record, score in hits:
            chunk = self.document_repository.get_chunk(session_id, record.chunk_id)
            if chunk is None:
                continue  # stale vector record — skip defensively
            document = self.document_repository.get_document(session_id, record.document_id)
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    session_id=chunk.session_id,
                    chunk_index=chunk.chunk_index,
                    filename=document.filename if document else "unknown",
                    text=chunk.text,
                    score=score,
                )
            )
        return results[: self.settings.top_k]
