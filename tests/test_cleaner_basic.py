"""Basic tests for TextCleaner.clean_document."""

from src.ingestion.clean_models import CleanedDocument
from src.ingestion.cleaner import TextCleaner
from src.ingestion.document_models import Page, ParsedDocument


class TestTextCleanerBasic:
    """Minimal guardrail tests for the cleaner pipeline."""

    def test_clean_document_returns_cleaned_document(self):
        """clean_document should return the Stage 2 CleanedDocument model."""
        cleaner = TextCleaner()
        parsed = ParsedDocument(
            file_path="/tmp/sample.pdf",
            file_type="pdf",
            pages=[Page(page_number=1, text="line1\n\n\nline2")],
        )

        result = cleaner.clean_document(parsed)

        assert isinstance(result, CleanedDocument)

    def test_clean_document_preserves_file_metadata(self):
        """file_path and file_type should be preserved from ParsedDocument."""
        cleaner = TextCleaner()
        parsed = ParsedDocument(
            file_path="/docs/spec.docx",
            file_type="docx",
            pages=[Page(page_number=1, text="正文内容")],
        )

        result = cleaner.clean_document(parsed)

        assert result.file_path == "/docs/spec.docx"
        assert result.file_type == "docx"

    def test_multi_page_input_keeps_stable_page_order_and_numbers(self):
        """Multi-page input should keep page ordering stable after cleaning."""
        cleaner = TextCleaner()
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(page_number=1, text="第一页内容"),
                Page(page_number=2, text="第二页内容"),
            ],
        )

        result = cleaner.clean_document(parsed)

        assert [page.page_number for page in result.pages] == [1, 2]
        assert result.pages[0].cleaned_text == "第一页内容"
        assert result.pages[1].cleaned_text == "第二页内容"

    def test_cleaned_text_reflects_basic_cleaning_changes(self):
        """cleaned_text should reflect core cleanup like line-break and punctuation normalization."""
        cleaner = TextCleaner()
        parsed = ParsedDocument(
            file_path="/tmp/sample.pdf",
            file_type="pdf",
            pages=[
                Page(
                    page_number=1,
                    text="标题:\r\n\r\n\r\n•  内容\t\tA",
                )
            ],
        )

        result = cleaner.clean_document(parsed)

        assert result.pages[0].cleaned_text == "标题：内容 A"
        assert result.pages[0].raw_text == "标题:\r\n\r\n\r\n•  内容\t\tA"

    def test_repeated_body_lines_are_not_removed_as_headers(self):
        """Repeated body lines should remain when they are not at the top of the page."""
        cleaner = TextCleaner()
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(page_number=1, text="HEADER\n正文A\n重复正文"),
                Page(page_number=2, text="HEADER\n正文B\n重复正文"),
            ],
        )

        result = cleaner.clean_document(parsed)

        assert [page.cleaned_text for page in result.pages] == [
            "正文A 重复正文",
            "正文B 重复正文",
        ]

    def test_multi_page_cleaning_keeps_page_boundaries_after_normalization(self):
        """Page-local cleaning should not collapse multiple pages into one."""
        cleaner = TextCleaner()
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(page_number=1, text="HEADER\n标题:\r\n\r\n\r\n•  内容\t\tA\nPage 1/2"),
                Page(page_number=2, text="HEADER\n第二页:\r\n\r\n\r\n•  内容\t\tB\nPage 2/2"),
            ],
        )

        result = cleaner.clean_document(parsed)

        assert [page.page_number for page in result.pages] == [1, 2]
        assert [page.cleaned_text for page in result.pages] == [
            "标题：内容 A",
            "第二页：内容 B",
        ]
