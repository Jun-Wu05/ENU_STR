"""Unit tests for PDF parser."""

import pytest
from unittest.mock import MagicMock, patch

from src.ingestion.document_models import ParsedDocument
from src.ingestion.parser_pdf import parse_pdf


class TestPDFParser:
    """Tests for parse_pdf function."""

    @patch("src.ingestion.parser_pdf.fitz.open")
    def test_returns_parsed_document(self, mock_fitz_open):
        """Test that parse_pdf returns a ParsedDocument instance."""
        # Setup mock
        mock_page = MagicMock()
        mock_page.get_text.return_value = "Sample text"
        mock_doc = MagicMock()
        mock_doc.__iter__ = MagicMock(return_value=iter([mock_page]))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # Execute
        result = parse_pdf("/test/sample.pdf")

        # Verify
        assert isinstance(result, ParsedDocument)
        assert result.file_path == "/test/sample.pdf"
        assert result.file_type == "pdf"

    @patch("src.ingestion.parser_pdf.fitz.open")
    def test_pages_count_greater_than_zero(self, mock_fitz_open):
        """Test that pages length is greater than zero after parsing."""
        # Setup mock with 3 pages
        mock_pages = [MagicMock() for _ in range(3)]
        for i, page in enumerate(mock_pages):
            page.get_text.return_value = f"Page {i + 1} content"
        
        mock_doc = MagicMock()
        mock_doc.__iter__ = MagicMock(return_value=iter(mock_pages))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # Execute
        result = parse_pdf("/test/multi_page.pdf")

        # Verify
        assert len(result.pages) > 0
        assert len(result.pages) == 3

    @patch("src.ingestion.parser_pdf.fitz.open")
    def test_text_not_empty(self, mock_fitz_open):
        """Test that each page has non-empty text."""
        # Setup mock
        mock_page = MagicMock()
        mock_page.get_text.return_value = "This is extracted text content."
        mock_doc = MagicMock()
        mock_doc.__iter__ = MagicMock(return_value=iter([mock_page]))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # Execute
        result = parse_pdf("/test/document.pdf")

        # Verify
        for page in result.pages:
            assert page.text != ""
            assert len(page.text) > 0
            assert page.text == "This is extracted text content."

    @patch("src.ingestion.parser_pdf.fitz.open")
    def test_handles_empty_text_gracefully(self, mock_fitz_open):
        """Test that parser handles pages with no text (returns empty string)."""
        # Setup mock with page returning None
        mock_page = MagicMock()
        mock_page.get_text.return_value = None
        mock_doc = MagicMock()
        mock_doc.__iter__ = MagicMock(return_value=iter([mock_page]))
        mock_doc.close = MagicMock()
        mock_fitz_open.return_value = mock_doc

        # Execute
        result = parse_pdf("/test/empty.pdf")

        # Verify
        assert len(result.pages) == 1
        assert result.pages[0].text == ""

    @patch("src.ingestion.parser_pdf.fitz.open")
    def test_raises_runtime_error_on_file_open_failure(self, mock_fitz_open):
        """Test that RuntimeError is raised when PDF cannot be opened."""
        # Setup mock to raise exception
        mock_fitz_open.side_effect = Exception("File not found")

        # Execute & Verify
        with pytest.raises(RuntimeError) as exc_info:
            parse_pdf("/test/nonexistent.pdf")
        
        assert "Failed to open PDF file" in str(exc_info.value)
