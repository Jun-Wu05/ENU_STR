"""Minimal routing regression tests for load_document."""

from unittest.mock import patch

from src.ingestion.document_models import ParsedDocument
from src.ingestion.loader import load_document


class TestLoaderRoutingMinimal:
    """Ensure file extension routing still works across doc types."""

    @patch("src.ingestion.loader.parse_pdf")
    @patch("src.ingestion.loader.parse_docx")
    def test_routes_pdf_and_docx_by_extension(self, mock_parse_docx, mock_parse_pdf):
        mock_parse_pdf.return_value = ParsedDocument(
            file_path="/test/sample.pdf",
            file_type="pdf",
            pages=[],
        )
        mock_parse_docx.return_value = ParsedDocument(
            file_path="/test/sample.docx",
            file_type="docx",
            pages=[],
        )

        pdf_result = load_document("/test/sample.pdf")
        docx_result = load_document("/test/sample.docx")

        mock_parse_pdf.assert_called_once_with("/test/sample.pdf")
        mock_parse_docx.assert_called_once_with("/test/sample.docx")
        assert pdf_result.file_type == "pdf"
        assert docx_result.file_type == "docx"
