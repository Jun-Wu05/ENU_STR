"""Unit tests for PDF parser."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.ingestion.document_models import ParsedDocument
from src.ingestion.parser_pdf import parse_pdf


class TestPDFParser:
    """Tests for parse_pdf function."""

    @patch("src.ingestion.parser_pdf.SimpleDirectoryReader")
    def test_returns_parsed_document(self, mock_reader_class):
        """parse_pdf should return a ParsedDocument instance."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [MagicMock(text="Sample text")]

        result = parse_pdf("/test/sample.pdf")

        assert isinstance(result, ParsedDocument)
        assert result.file_path == "/test/sample.pdf"
        assert result.file_type == "pdf"
        assert len(result.pages) == 1

    @patch("src.ingestion.parser_pdf.SimpleDirectoryReader")
    def test_pages_count_greater_than_zero(self, mock_reader_class):
        """Returned pages should match the number of extracted document chunks."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [
            MagicMock(text="Page 1 content"),
            MagicMock(text="Page 2 content"),
            MagicMock(text="Page 3 content"),
        ]

        result = parse_pdf("/test/multi_page.pdf")

        assert len(result.pages) > 0
        assert len(result.pages) == 3
        assert [page.page_number for page in result.pages] == [1, 2, 3]

    @patch("src.ingestion.parser_pdf.SimpleDirectoryReader")
    def test_text_not_empty(self, mock_reader_class):
        """Each page should preserve non-empty extracted text."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [MagicMock(text="This is extracted text content.")]

        result = parse_pdf("/test/document.pdf")

        for page in result.pages:
            assert page.text != ""
            assert len(page.text) > 0
            assert page.text == "This is extracted text content."

    @patch("src.ingestion.parser_pdf.SimpleDirectoryReader")
    def test_handles_empty_text_gracefully(self, mock_reader_class):
        """Pages with no text should be normalized to empty strings."""
        mock_reader = mock_reader_class.return_value
        mock_reader.load_data.return_value = [MagicMock(text=None)]

        result = parse_pdf("/test/empty.pdf")

        assert len(result.pages) == 1
        assert result.pages[0].text == ""

    @patch("src.ingestion.parser_pdf.SimpleDirectoryReader")
    def test_raises_runtime_error_on_file_open_failure(self, mock_reader_class):
        """PDF open failures should be normalized as RuntimeError."""
        mock_reader_class.side_effect = Exception("File not found")

        with pytest.raises(RuntimeError) as exc_info:
            parse_pdf("/test/nonexistent.pdf")

        assert "无法打开 PDF 文件" in str(exc_info.value)

    def test_parses_real_sample_pdf(self):
        """A lightweight real PDF sample from data should be parseable."""
        sample_path = Path("data/word_short.pdf")
        if not sample_path.exists():
            pytest.skip("sample PDF not present")

        result = parse_pdf(str(sample_path))

        assert result.file_type == "pdf"
        assert len(result.pages) > 0
        assert any(page.text.strip() for page in result.pages)
