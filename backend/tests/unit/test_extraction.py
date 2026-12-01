"""Unit tests: text extraction for PDF / TXT / Markdown (FR-15..FR-17)."""

from __future__ import annotations

import pytest

from app.core.exceptions import EmptyDocumentError, ExtractionError
from app.services.extraction_service import extract_text
from tests.conftest import pdf_bytes


class TestPdfExtraction:
    def test_extracts_text_from_single_page(self):
        text = extract_text("doc.pdf", pdf_bytes("Hello DevAssist"))
        assert "Hello DevAssist" in text

    def test_extracts_all_pages_in_order(self):
        import pymupdf

        document = pymupdf.open()
        document.new_page().insert_text((72, 72), "PAGE-ONE")
        document.new_page().insert_text((72, 72), "PAGE-TWO")
        data = document.tobytes()
        document.close()

        text = extract_text("doc.pdf", data)
        assert text.index("PAGE-ONE") < text.index("PAGE-TWO")

    def test_malformed_pdf_raises_extraction_error(self):
        with pytest.raises(ExtractionError):
            extract_text("broken.pdf", b"%PDF-1.7\nnot actually a pdf")

    def test_pdf_without_text_raises_empty_document(self):
        import pymupdf

        document = pymupdf.open()
        document.new_page()  # blank page, no text
        data = document.tobytes()
        document.close()
        with pytest.raises(EmptyDocumentError):
            extract_text("blank.pdf", data)


class TestTxtExtraction:
    def test_round_trips_utf8(self):
        content = "def hello():\n    return 'héllo ✓'\n"
        assert extract_text("code.txt", content.encode("utf-8")) == content

    def test_invalid_utf8_raises(self):
        with pytest.raises(ExtractionError):
            extract_text("bad.txt", b"\xff\xfe invalid")

    def test_whitespace_only_raises_empty_document(self):
        with pytest.raises(EmptyDocumentError):
            extract_text("blank.txt", b"   \n\t  \n")


class TestMarkdownExtraction:
    def test_preserves_structure_and_code_blocks(self):
        content = (
            "# Title\n\nSome prose.\n\n"
            "```python\nif x < 10:\n    print('small')\n```\n\n"
            "- item one\n- item two\n"
        )
        extracted = extract_text("notes.md", content.encode("utf-8"))
        assert "# Title" in extracted
        assert "```python" in extracted
        assert "print('small')" in extracted
        assert "- item one" in extracted


class TestUnsupported:
    def test_unsupported_extension_raises(self):
        with pytest.raises(ExtractionError):
            extract_text("archive.zip", b"anything")
