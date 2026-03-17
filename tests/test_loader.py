"""Unit tests for document loader."""

from unittest.mock import patch

import pytest

from src.ingestion.document_models import ParsedDocument, UnsupportedFileTypeError
from src.ingestion.loader import load_document


class TestLoader:
    """Tests for load_document function."""

    @patch("src.ingestion.loader.parse_pdf")
    def test_loads_pdf_file(self, mock_parse_pdf):
        """PDF files should be routed to parse_pdf."""
        expected_doc = ParsedDocument(
            file_path="/test/sample.pdf",
            file_type="pdf",
            pages=[],
        )
        mock_parse_pdf.return_value = expected_doc

        result = load_document("/test/sample.pdf")

        mock_parse_pdf.assert_called_once_with("/test/sample.pdf")
        assert result.file_type == "pdf"
        assert result.file_path == "/test/sample.pdf"

    @patch("src.ingestion.loader.parse_pdf")
    def test_loads_pdf_with_uppercase_extension(self, mock_parse_pdf):
        """PDF files with uppercase extensions should still be routed correctly."""
        expected_doc = ParsedDocument(
            file_path="/test/sample.PDF",
            file_type="pdf",
            pages=[],
        )
        mock_parse_pdf.return_value = expected_doc

        result = load_document("/test/sample.PDF")

        mock_parse_pdf.assert_called_once_with("/test/sample.PDF")
        assert result is expected_doc

    @patch("src.ingestion.loader.parse_docx")
    def test_loads_docx_file(self, mock_parse_docx):
        """DOCX files should be routed to parse_docx."""
        expected_doc = ParsedDocument(
            file_path="/test/sample.docx",
            file_type="docx",
            pages=[],
        )
        mock_parse_docx.return_value = expected_doc

        result = load_document("/test/sample.docx")

        mock_parse_docx.assert_called_once_with("/test/sample.docx")
        assert result.file_type == "docx"
        assert result.file_path == "/test/sample.docx"

    @patch("src.ingestion.loader.parse_docx")
    def test_loads_docx_with_uppercase_extension(self, mock_parse_docx):
        """DOCX files with uppercase extensions should still be routed correctly."""
        expected_doc = ParsedDocument(
            file_path="/test/sample.DOCX",
            file_type="docx",
            pages=[],
        )
        mock_parse_docx.return_value = expected_doc

        result = load_document("/test/sample.DOCX")

        mock_parse_docx.assert_called_once_with("/test/sample.DOCX")
        assert result is expected_doc

    def test_raises_error_for_unsupported_file_type(self):
        """Unsupported extensions should raise UnsupportedFileTypeError."""
        with pytest.raises(UnsupportedFileTypeError) as exc_info:
            load_document("/test/sample.txt")

        assert exc_info.value.file_type == ".txt"
        assert "不支持的文件类型" in str(exc_info.value)

    def test_raises_error_for_no_extension(self):
        """Files without extension should raise UnsupportedFileTypeError."""
        with pytest.raises(UnsupportedFileTypeError) as exc_info:
            load_document("/test/sample")

        assert exc_info.value.file_type == ""
        assert "不支持的文件类型" in str(exc_info.value)
