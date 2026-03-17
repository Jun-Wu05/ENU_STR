"""Tests for Stage 2 layout analysis."""

from src.ingestion.clean_models import CleanedDocument, CleanedPage
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.layout_models import LayoutBlockType


def make_cleaned_document(*page_texts: str) -> CleanedDocument:
    """Create a minimal cleaned document for layout tests."""
    pages = [
        CleanedPage(
            page_number=index,
            raw_text=text,
            cleaned_text=text,
        )
        for index, text in enumerate(page_texts, start=1)
    ]
    return CleanedDocument(
        file_path="/tmp/layout.pdf",
        file_type="pdf",
        pages=pages,
    )


class TestLayoutAnalyzer:
    """Tests for block detection and classification priority."""

    def test_detects_table_blocks(self):
        analyzer = LayoutAnalyzer()

        block_type = analyzer.detect_block_type("字段 | 类型 | 说明")

        assert block_type == LayoutBlockType.TABLE

    def test_detects_title_blocks(self):
        analyzer = LayoutAnalyzer()

        block_type = analyzer.detect_block_type("第一章 总则")

        assert block_type == LayoutBlockType.TITLE

    def test_detects_paragraph_blocks(self):
        analyzer = LayoutAnalyzer()

        block_type = analyzer.detect_block_type("这是普通段落内容，不属于标题、列表或表格。")

        assert block_type == LayoutBlockType.PARAGRAPH

    def test_numeric_enum_with_fullwidth_colon_is_classified_as_list(self):
        """Core enum lines should be treated as list items, not generic text."""
        analyzer = LayoutAnalyzer()

        block_type = analyzer.detect_block_type("1：低危")

        assert block_type == LayoutBlockType.LIST

    def test_table_pattern_should_win_over_title_like_prefix(self):
        """A table-looking row should not be downgraded because it starts with '1.'."""
        analyzer = LayoutAnalyzer()

        block_type = analyzer.detect_block_type("1. 字段 | 类型 | 说明")

        assert block_type == LayoutBlockType.TABLE

    def test_analyze_document_preserves_page_numbers_and_detects_mixed_blocks(self):
        analyzer = LayoutAnalyzer()
        document = make_cleaned_document(
            "第一章 总则\n字段 | 类型 | 说明\n普通段落",
            "1：低危\n2：中危",
        )

        layout_document = analyzer.analyze_document(document)

        assert [page.page_number for page in layout_document.pages] == [1, 2]
        assert layout_document.pages[0].blocks[0].block_type == LayoutBlockType.TITLE
        assert layout_document.pages[0].blocks[1].block_type == LayoutBlockType.TABLE
        assert layout_document.pages[0].blocks[2].block_type == LayoutBlockType.PARAGRAPH
        assert layout_document.pages[1].blocks[0].block_type == LayoutBlockType.LIST

