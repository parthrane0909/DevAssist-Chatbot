"""Chunk and vector-record entities."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.models.session import new_uuid


@dataclass
class Chunk:
    """A deterministic character-based slice of an extracted document."""

    chunk_id: str = field(default_factory=new_uuid)
    document_id: str = ""
    session_id: str = ""
    chunk_index: int = 0
    text: str = ""


@dataclass
class VectorRecord:
    """Maps one FAISS vector id to the chunk/document/session it represents."""

    vector_id: str = field(default_factory=new_uuid)
    chunk_id: str = ""
    document_id: str = ""
    session_id: str = ""
