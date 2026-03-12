"""Unit tests for CleanDocument data model."""

from src.ingestion.document_models import CleanDocument, Page


class TestCleanDocument:
    """Tests for CleanDocument model."""

    def test_create_instance_successfully(self):
        """Can create a CleanDocument instance successfully."""
        document = CleanDocument(
            file_path="/tmp/sample.pdf",
            file_type="pdf",
            pages=[Page(page_number=1, text="hello world")],
            cleaned_at="2026-03-12T12:00:00",
        )

        assert isinstance(document, CleanDocument)

    def test_file_path_preserved(self):
        """file_path is preserved correctly."""
        document = CleanDocument(
            file_path="/data/report.docx",
            file_type="docx",
            pages=[Page(page_number=1, text="content")],
            cleaned_at="2026-03-12T12:00:00",
        )

        assert document.file_path == "/data/report.docx"

    def test_file_type_preserved(self):
        """file_type is preserved correctly."""
        document = CleanDocument(
            file_path="/data/report.txt",
            file_type="txt",
            pages=[Page(page_number=1, text="content")],
            cleaned_at="2026-03-12T12:00:00",
        )

        assert document.file_type == "txt"

    def test_text_preserved(self):
        """text is preserved correctly."""
        document = CleanDocument(
            file_path="/data/a.pdf",
            file_type="pdf",
            pages=[Page(page_number=1, text="保留这段文本")],
            cleaned_at="2026-03-12T12:00:00",
        )

        assert document.pages[0].text == "保留这段文本"

    def test_text_field_is_string(self):
        """text field value is string."""
        document = CleanDocument(
            file_path="/data/b.pdf",
            file_type="pdf",
            pages=[Page(page_number=1, text="string text")],
            cleaned_at="2026-03-12T12:00:00",
        )

        assert isinstance(document.pages[0].text, str)
