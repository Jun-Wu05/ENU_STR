"""Unit tests for document loader."""

import pytest
from unittest.mock import MagicMock, patch

from src.ingestion.document_models import ParsedDocument
from src.ingestion.loader import load_document


class TestLoader:
    """Tests for load_document function."""

    @patch("src.ingestion.loader.parse_pdf")
    def test_loads_pdf_file(self, mock_parse_pdf):
        """Test that PDF files are routed to parse_pdf."""
        # Setup mock
        expected_doc = ParsedDocument(
            file_path="/test/sample.pdf",
            file_type="pdf",
            pages=[]
        )
        mock_parse_pdf.return_value = expected_doc

        # Execute
        result = load_document("/test/sample.pdf")

        # Verify
        mock_parse_pdf.assert_called_once_with("/test/sample.pdf")
        assert result.file_type == "pdf"
        assert result.file_path == "/test/sample.pdf"

    @patch("src.ingestion.loader.parse_pdf")
    def test_loads_pdf_with_uppercase_extension(self, mock_parse_pdf):
        """Test that PDF files with uppercase extension are handled."""
        # Setup mock
        expected_doc = ParsedDocument(
            file_path="/test/sample.PDF",
            file_type="pdf",
            pages=[]
        )
        mock_parse_pdf.return_value = expected_doc

        # Execute
        result = load_document("/test/sample.PDF")

        # Verify
        mock_parse_pdf.assert_called_once_with("/test/sample.PDF")

    @patch("src.ingestion.loader.parse_docx")
    def test_loads_docx_file(self, mock_parse_docx):
        """Test that DOCX files are routed to parse_docx."""
        # Setup mock
        expected_doc = ParsedDocument(
            file_path="/test/sample.docx",
            file_type="docx",
            pages=[]
        )
        mock_parse_docx.return_value = expected_doc

        # Execute
        result = load_document("/test/sample.docx")

        # Verify
        mock_parse_docx.assert_called_once_with("/test/sample.docx")
        assert result.file_type == "docx"
        assert result.file_path == "/test/sample.docx"

    @patch("src.ingestion.loader.parse_docx")
    def test_loads_docx_with_uppercase_extension(self, mock_parse_docx):
        """Test that DOCX files with uppercase extension are handled."""
        # Setup mock
        expected_doc = ParsedDocument(
            file_path="/test/sample.DOCX",
            file_type="docx",
            pages=[]
        )
        mock_parse_docx.return_value = expected_doc

        # Execute
        result = load_document("/test/sample.DOCX")

        # Verify
        mock_parse_docx.assert_called_once_with("/test/sample.DOCX")

    def test_raises_error_for_unsupported_file_type(self):
        """Test that ValueError is raised for unsupported file types."""
        # Execute & Verify
        with pytest.raises(ValueError) as exc_info:
            load_document("/test/sample.txt")
        
        assert "Unsupported file type" in str(exc_info.value)

    def test_raises_error_for_no_extension(self):
        """Test that ValueError is raised for files without extension."""
        # Execute & Verify
        with pytest.raises(ValueError) as exc_info:
            load_document("/test/sample")
        
        assert "Unsupported file type" in str(exc_info.value)
