"""Unit tests for DOCX parser."""

import pytest
from unittest.mock import MagicMock, patch

from src.ingestion.document_models import ParsedDocument
from src.ingestion.parser_docx import parse_docx


class TestDOCXParser:
    """Tests for parse_docx function."""

    @patch("src.ingestion.parser_docx.Document")
    def test_returns_parsed_document(self, mock_document_class):
        """Test that parse_docx returns a ParsedDocument instance."""
        # Setup mock
        mock_paragraph = MagicMock()
        mock_paragraph.text = "Sample paragraph text."
        mock_doc = MagicMock()
        mock_doc.paragraphs = [mock_paragraph]
        mock_document_class.return_value = mock_doc

        # Execute
        result = parse_docx("/test/sample.docx")

        # Verify
        assert isinstance(result, ParsedDocument)
        assert result.file_path == "/test/sample.docx"
        assert result.file_type == "docx"

    @patch("src.ingestion.parser_docx.Document")
    def test_text_not_empty(self, mock_document_class):
        """Test that extracted text is not empty."""
        # Setup mock
        mock_paragraphs = [
            MagicMock(text="First paragraph content."),
            MagicMock(text="Second paragraph content."),
            MagicMock(text="Third paragraph content."),
        ]
        mock_doc = MagicMock()
        mock_doc.paragraphs = mock_paragraphs
        mock_document_class.return_value = mock_doc

        # Execute
        result = parse_docx("/test/document.docx")

        # Verify
        assert len(result.pages) == 1
        assert result.pages[0].text != ""
        assert "First paragraph content." in result.pages[0].text
        assert "Second paragraph content." in result.pages[0].text
        assert "Third paragraph content." in result.pages[0].text

    @patch("src.ingestion.parser_docx.Document")
    def test_filters_empty_paragraphs(self, mock_document_class):
        """Test that empty paragraphs are filtered out."""
        # Setup mock with mixed empty and non-empty paragraphs
        mock_paragraphs = [
            MagicMock(text="Valid content"),
            MagicMock(text=""),
            MagicMock(text=None),
            MagicMock(text="Another valid content"),
        ]
        mock_doc = MagicMock()
        mock_doc.paragraphs = mock_paragraphs
        mock_document_class.return_value = mock_doc

        # Execute
        result = parse_docx("/test/mixed.docx")

        # Verify
        text = result.pages[0].text
        assert "Valid content" in text
        assert "Another valid content" in text

    @patch("src.ingestion.parser_docx.Document")
    def test_raises_runtime_error_on_file_open_failure(self, mock_document_class):
        """Test that RuntimeError is raised when DOCX cannot be opened."""
        # Setup mock to raise exception
        mock_document_class.side_effect = Exception("File not found")

        # Execute & Verify
        with pytest.raises(RuntimeError) as exc_info:
            parse_docx("/test/nonexistent.docx")
        
        assert "Failed to open DOCX file" in str(exc_info.value)
