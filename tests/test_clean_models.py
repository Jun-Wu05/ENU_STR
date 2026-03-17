"""Unit tests for Stage 2 cleaning data models."""

from src.ingestion.clean_models import CleanedDocument, CleanedPage, CleaningConfig


class TestCleanedPage:
    """Tests for the cleaned single-page model."""

    def test_create_instance_successfully(self):
        """Can create a CleanedPage instance successfully."""
        page = CleanedPage(
            page_number=1,
            raw_text="raw page text",
            cleaned_text="cleaned page text",
            removed_chars=3,
        )

        assert isinstance(page, CleanedPage)
        assert page.page_number == 1
        assert page.raw_text == "raw page text"
        assert page.cleaned_text == "cleaned page text"
        assert page.removed_chars == 3


class TestCleanedDocument:
    """Tests for the cleaned document model."""

    def test_create_instance_successfully(self):
        """Can create a CleanedDocument instance successfully."""
        document = CleanedDocument(
            file_path="/tmp/sample.pdf",
            file_type="pdf",
            pages=[
                CleanedPage(
                    page_number=1,
                    raw_text="raw text",
                    cleaned_text="cleaned text",
                )
            ],
        )

        assert isinstance(document, CleanedDocument)

    def test_file_metadata_preserved(self):
        """file_path and file_type are preserved correctly."""
        document = CleanedDocument(
            file_path="/data/report.docx",
            file_type="docx",
            pages=[
                CleanedPage(
                    page_number=1,
                    raw_text="raw",
                    cleaned_text="cleaned",
                )
            ],
        )

        assert document.file_path == "/data/report.docx"
        assert document.file_type == "docx"

    def test_pages_list_is_preserved(self):
        """pages should be stored in the same order they are passed in."""
        first_page = CleanedPage(
            page_number=1,
            raw_text="page 1 raw",
            cleaned_text="page 1 clean",
        )
        second_page = CleanedPage(
            page_number=2,
            raw_text="page 2 raw",
            cleaned_text="page 2 clean",
        )

        document = CleanedDocument(
            file_path="/data/report.pdf",
            file_type="pdf",
            pages=[first_page, second_page],
        )

        assert document.pages == [first_page, second_page]
        assert [page.page_number for page in document.pages] == [1, 2]

    def test_total_removed_chars_is_computed_from_pages(self):
        """total_removed_chars should default to the sum of page removals."""
        document = CleanedDocument(
            file_path="/data/report.pdf",
            file_type="pdf",
            pages=[
                CleanedPage(
                    page_number=1,
                    raw_text="abcdef",
                    cleaned_text="abc",
                    removed_chars=3,
                ),
                CleanedPage(
                    page_number=2,
                    raw_text="12345",
                    cleaned_text="1234",
                    removed_chars=1,
                ),
            ],
        )

        assert document.total_removed_chars == 4

    def test_cleaning_stats_defaults_to_empty_dict(self):
        """cleaning_stats should default to an empty dictionary."""
        document = CleanedDocument(
            file_path="/data/report.pdf",
            file_type="pdf",
            pages=[
                CleanedPage(
                    page_number=1,
                    raw_text="raw",
                    cleaned_text="clean",
                )
            ],
        )

        assert document.cleaning_stats == {}
        assert isinstance(document.cleaning_timestamp, str)


class TestCleaningConfig:
    """Tests for cleaning configuration."""

    def test_default_values_are_available(self):
        """Default configuration values should be populated."""
        config = CleaningConfig()

        assert config.normalize_whitespace is True
        assert config.remove_extra_newlines is True
        assert config.strip_whitespace is True
        assert config.remove_empty_lines is True
        assert config.min_line_length == 0

    def test_custom_values_can_be_overridden(self):
        """Custom configuration values should be preserved."""
        config = CleaningConfig(
            normalize_whitespace=False,
            remove_extra_newlines=False,
            strip_whitespace=False,
            remove_empty_lines=False,
            min_line_length=8,
        )

        assert config.normalize_whitespace is False
        assert config.remove_extra_newlines is False
        assert config.strip_whitespace is False
        assert config.remove_empty_lines is False
        assert config.min_line_length == 8
