"""In-memory FAISS vector storage, isolated per session.

One ``IndexFlatIP`` per session over L2-normalized vectors gives cosine
similarity via inner product. Each FAISS position is mapped to a
:class:`VectorRecord` (chunk/document/session metadata).

Removals rebuild the affected session index from stored vectors — simple,
deterministic, and safe for an MVP-scale corpus. There is no persistence:
a restart leaves every index empty, which is intentional.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

import faiss
import numpy as np

from app.core.exceptions import VectorStoreError
from app.models.chunk import VectorRecord


@dataclass
class SessionIndex:
    """Vectors + metadata for a single session."""

    dimension: int
    index: faiss.IndexFlatIP = field(init=False)
    vectors: list[np.ndarray] = field(default_factory=list)
    records: list[VectorRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.index = faiss.IndexFlatIP(self.dimension)


class VectorRepository:
    """Store, search, and evict normalized vectors per session."""

    def __init__(self) -> None:
        self._sessions: dict[str, SessionIndex] = {}
        # Reentrant: reads are taken under the same lock as writes so a
        # concurrent upload (add/remove in a worker thread) can never mutate a
        # FAISS index while another worker thread is searching it (faiss
        # releases the GIL inside native code). RLock keeps internal read
        # helpers (count ← has_session) composable without deadlocking.
        self._lock = threading.RLock()

    # --- writes -----------------------------------------------------------
    def add(self, session_id: str, vectors: np.ndarray, records: list[VectorRecord]) -> None:
        """Add normalized vectors and their metadata records for a session."""
        if vectors.ndim != 2 or vectors.shape[0] != len(records):
            raise VectorStoreError("Vector/metadata count mismatch.")
        if vectors.shape[0] == 0:
            return
        array = np.ascontiguousarray(vectors, dtype=np.float32)
        with self._lock:
            existing = self._sessions.get(session_id)
            if existing is not None and existing.dimension != array.shape[1]:
                raise VectorStoreError("Embedding dimension does not match the session index.")
            session_index = self._sessions.setdefault(
                session_id, SessionIndex(dimension=int(array.shape[1]))
            )
            session_index.index.add(array)
            session_index.vectors.extend(array[i] for i in range(array.shape[0]))
            session_index.records.extend(records)

    def remove_document(self, session_id: str, document_id: str) -> int:
        """Drop every vector belonging to a document; returns vectors removed."""
        with self._lock:
            session_index = self._sessions.get(session_id)
            if session_index is None:
                return 0
            kept = [
                (vector, record)
                for vector, record in zip(session_index.vectors, session_index.records)
                if record.document_id != document_id
            ]
            removed = len(session_index.records) - len(kept)
            if removed == 0:
                return 0
            rebuilt = SessionIndex(dimension=session_index.dimension)
            if kept:
                matrix = np.ascontiguousarray(
                    np.stack([vector for vector, _ in kept]), dtype=np.float32
                )
                rebuilt.index.add(matrix)
                rebuilt.vectors = [vector for vector, _ in kept]
                rebuilt.records = [record for _, record in kept]
            self._sessions[session_id] = rebuilt
            return removed

    def clear_session(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    # --- reads ------------------------------------------------------------
    def search(
        self, session_id: str, query_vector: np.ndarray, top_k: int
    ) -> list[tuple[VectorRecord, float]]:
        """Return up to ``top_k`` (record, score) pairs, best score first."""
        with self._lock:
            session_index = self._sessions.get(session_id)
            if session_index is None or session_index.index.ntotal == 0:
                return []
            query = np.ascontiguousarray(query_vector, dtype=np.float32).reshape(1, -1)
            if query.shape[1] != session_index.dimension:
                raise VectorStoreError(
                    "Query embedding dimension does not match the session index."
                )
            k = min(top_k, session_index.index.ntotal)
            scores, positions = session_index.index.search(query, k)
            results: list[tuple[VectorRecord, float]] = []
            for score, position in zip(scores[0], positions[0]):
                if position < 0:
                    continue
                results.append((session_index.records[int(position)], float(score)))
            return results

    def count(self, session_id: str) -> int:
        with self._lock:
            session_index = self._sessions.get(session_id)
            return 0 if session_index is None else int(session_index.index.ntotal)

    def has_session(self, session_id: str) -> bool:
        return self.count(session_id) > 0
