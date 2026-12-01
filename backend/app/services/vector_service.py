"""Domain-level vector operations built on top of :class:`VectorRepository`.

Turns ``(session, document, chunks, embeddings)`` into FAISS records and
provides session-scoped search / eviction helpers.
"""

from __future__ import annotations

import numpy as np

from app.models.chunk import Chunk, VectorRecord
from app.repositories.vector_repository import VectorRepository

ScoredRecord = tuple[VectorRecord, float]


class VectorService:
    def __init__(self, repository: VectorRepository) -> None:
        self.repository = repository

    # --- writes -----------------------------------------------------------
    def index_document(
        self,
        session_id: str,
        document_id: str,
        chunks: list[Chunk],
        embeddings: np.ndarray,
    ) -> int:
        """Add one document's chunks to the session index; returns vectors added."""
        if len(chunks) != embeddings.shape[0]:
            raise ValueError("chunks and embeddings must have the same length.")
        records = [
            VectorRecord(chunk_id=chunk.chunk_id, document_id=document_id, session_id=session_id)
            for chunk in chunks
        ]
        self.repository.add(session_id, embeddings, records)
        return len(records)

    def remove_document(self, session_id: str, document_id: str) -> int:
        """Evict a document's vectors from the session index."""
        return self.repository.remove_document(session_id, document_id)

    def clear_session(self, session_id: str) -> None:
        self.repository.clear_session(session_id)

    # --- reads ------------------------------------------------------------
    def search(self, session_id: str, query_vector: np.ndarray, top_k: int) -> list[ScoredRecord]:
        """Top-``top_k`` chunk records for a session, best cosine score first."""
        if top_k <= 0:
            return []
        return self.repository.search(session_id, query_vector, top_k)

    def has_documents(self, session_id: str) -> bool:
        return self.repository.has_session(session_id)

    def count(self, session_id: str) -> int:
        return self.repository.count(session_id)
