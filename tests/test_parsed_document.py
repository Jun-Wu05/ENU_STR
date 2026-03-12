"""Unit tests for ParsedDocument model."""

import pytest
from src.ingestion.document_models import Page, ParsedDocument


class TestParsedDocumentPages:
    """Tests for ParsedDocument.pages functionality."""

    def test_pages_accepts_list_of_pages(self):
        """Test that pages can accept a list of Page objects."""
        pages = [
            Page(page_number=1, text="First page content"),
            Page(page_number=2, text="Second page content"),
            Page(page_number=3, text="Third page content"),
        ]

        doc = ParsedDocument(
            file_path="/test/document.pdf",
            file_type="pdf",
            pages=pages,
        )

        assert doc.pages == pages
        assert all(isinstance(page, Page) for page in doc.pages)

    def test_pages_length_correct(self):
        """Test that pages length is correctly maintained."""
        pages = [
            Page(page_number=1, text="Page 1"),
            Page(page_number=2, text="Page 2"),
            Page(page_number=3, text="Page 3"),
            Page(page_number=4, text="Page 4"),
            Page(page_number=5, text="Page 5"),
        ]

        doc = ParsedDocument(
            file_path="/test/document.pdf",
            file_type="pdf",
            pages=pages,
        )

        assert len(doc.pages) == 5

    def test_pages_empty_list(self):
        """Test that pages can be an empty list."""
        doc = ParsedDocument(
            file_path="/test/document.pdf",
            file_type="pdf",
            pages=[],
        )

        assert doc.pages == []
        assert len(doc.pages) == 0

    def test_pages_single_page(self):
        """Test that pages can contain a single Page."""
        pages = [Page(page_number=1, text="Only page")]

        doc = ParsedDocument(
            file_path="/test/document.txt",
            file_type="txt",
            pages=pages,
        )

        assert len(doc.pages) == 1
        assert doc.pages[0].page_number == 1
        assert doc.pages[0].text == "Only page"
