"""Upload orchestration: extraction → chunking → embedding → indexing.

Heavy CPU work (text extraction, embedding generation, FAISS inserts) runs in
worker threads so the FastAPI event loop stays responsive. Uploaded bytes are
processed in memory only; nothing is written to disk.
"""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass

from app.core.config import Settings
from app.core.exceptions import DevAssistError, EmptyDocumentError, EmbeddingError
from app.models.chunk import Chunk
from app.models.document import STATUS_COMPLETED, STATUS_PROCESSING, Document
from app.repositories.document_repository import DocumentRepository
from app.services.chunking_service import chunk_text
from app.services.embedding_service import EmbeddingService
from app.services.extraction_service import extract_text
from app.services.vector_service import VectorService


@dataclass(frozen=True)
class UploadResult:
    document_id: str
    filename: str
    chunks_processed: int


class DocumentService:
    def __init__(
        self,
        settings: Settings,
        document_repository: DocumentRepository,
        vector_service: VectorService,
        embedding_service: EmbeddingService,
    ) -> None:
        self.settings = settings
        self.document_repository = document_repository
        self.vector_service = vector_service
        self.embedding_service = embedding_service

    async def process_upload(self, session_id: str, filename: str, data: bytes) -> UploadResult:
        """Run the full ingestion pipeline for one validated upload."""
        file_type = os.path.splitext(filename)[1].lower().lstrip(".")

        text = await asyncio.to_thread(extract_text, filename, data)
        chunks_text = await asyncio.to_thread(
            chunk_text, text, self.settings.chunk_size, self.settings.chunk_overlap
        )
        if not chunks_text:
            raise EmptyDocumentError()

        embeddings = await asyncio.to_thread(self.embedding_service.embed, chunks_text)

        document = Document(
            session_id=session_id,
            filename=filename,
            file_type=file_type,
            file_size=len(data),
            processing_status=STATUS_PROCESSING,
        )
        chunks = [
            Chunk(
                document_id=document.document_id,
                session_id=session_id,
                chunk_index=index,
                text=chunk,
            )
            for index, chunk in enumerate(chunks_text)
        ]

        try:
            added = await asyncio.to_thread(
                self.vector_service.index_document,
                session_id,
                document.document_id,
                chunks,
                embeddings,
            )
            if added != len(chunks):
                raise EmbeddingError("Not all chunks could be indexed.")
        except DevAssistError:
            raise
        except Exception as exc:  # noqa: BLE001 - mapped to a typed error below
            raise EmbeddingError() from exc

        document.processing_status = STATUS_COMPLETED
        self.document_repository.add_document(document, chunks)
        return UploadResult(
            document_id=document.document_id,
            filename=filename,
            chunks_processed=len(chunks),
        )
