"""Text extraction for the three supported formats.

PDF      → PyMuPDF (all pages, reading order)
TXT / MD → UTF-8 decode of the original content (Markdown structure kept)

OCR is out of MVP scope. Extracted text is returned as a plain string; the
original bytes are never written to disk.
"""

from __future__ import annotations

import io
import os

import pymupdf  # PyMuPDF

from app.core.exceptions import EmptyDocumentError, ExtractionError

PDF_EXT = ".pdf"
TEXT_EXTENSIONS = {".txt", ".md"}


def extract_text(filename: str, data: bytes) -> str:
    """Extract document text; raises typed errors for unreadable/empty files."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == PDF_EXT:
        return _extract_pdf(data)
    if ext in TEXT_EXTENSIONS:
        return _extract_plain_text(data)
    raise ExtractionError(f"Unsupported file type for extraction: {ext or '(none)'}")


def _extract_pdf(data: bytes) -> str:
    try:
        with pymupdf.open(stream=io.BytesIO(data), filetype="pdf") as document:
            if document.needs_pass:
                raise ExtractionError("The PDF is password-protected and cannot be read.")
            pages = [page.get_text("text") for page in document]
    except ExtractionError:
        raise
    except Exception as exc:  # malformed/unsupported PDF structure
        raise ExtractionError("The PDF file is malformed and could not be read.") from exc

    text = "\n".join(pages).strip()
    if not text:
        raise EmptyDocumentError()
    return text


def _extract_plain_text(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ExtractionError("The file could not be decoded as UTF-8 text.") from exc
    if not text.strip():
        raise EmptyDocumentError()
    return text
