"""Unit tests for DOCX parser."""

from unittest.mock import MagicMock, patch

import pytest

from src.ingestion.document_models import ParsedDocument
from src.ingestion.parser_docx import parse_docx


class TestDOCXParser:
    """Tests for parse_docx function."""

    @patch("src.ingestion.parser_docx.DocxReader")
    def test_returns_parsed_document(self, mock_reader_class):
        """parse_docx should return a ParsedDocument instance."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [MagicMock(text="Sample paragraph text.")]

        result = parse_docx("/test/sample.docx")

        assert isinstance(result, ParsedDocument)
        assert result.file_path == "/test/sample.docx"
        assert result.file_type == "docx"
        assert len(result.pages) == 1
        assert result.pages[0].page_number == 1

    @patch("src.ingestion.parser_docx.DocxReader")
    def test_text_not_empty(self, mock_reader_class):
        """Extracted DOCX text should combine all non-empty document chunks."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [
            MagicMock(text="First paragraph content."),
            MagicMock(text="Second paragraph content."),
            MagicMock(text="Third paragraph content."),
        ]

        result = parse_docx("/test/document.docx")

        assert len(result.pages) == 1
        assert result.pages[0].text != ""
        assert "First paragraph content." in result.pages[0].text
        assert "Second paragraph content." in result.pages[0].text
        assert "Third paragraph content." in result.pages[0].text

    @patch("src.ingestion.parser_docx.DocxReader")
    def test_filters_empty_text_chunks(self, mock_reader_class):
        """Empty document chunks should be filtered out of the final text."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [
            MagicMock(text="Valid content"),
            MagicMock(text=""),
            MagicMock(text=None),
            MagicMock(text="Another valid content"),
        ]

        result = parse_docx("/test/mixed.docx")

        text = result.pages[0].text
        assert "Valid content" in text
        assert "Another valid content" in text
        assert "\n\n" not in text

    @patch("src.ingestion.parser_docx.DocxReader")
    def test_raises_runtime_error_on_file_open_failure(self, mock_reader_class):
        """DOCX open failures should be normalized as RuntimeError."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.side_effect = Exception("File not found")

        with pytest.raises(RuntimeError) as exc_info:
            parse_docx("/test/nonexistent.docx")

        assert "无法打开 DOCX 文件" in str(exc_info.value)
