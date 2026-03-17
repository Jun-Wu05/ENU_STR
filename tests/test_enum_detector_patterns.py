"""Tests for Stage 3 Batch 1 enum detection patterns."""

from src.detection.enum_detector import EnumDetector
from src.detection.enum_models import EnumCandidate
from src.ingestion.node_models import TextNode


def make_node(text: str, *, node_id: str = "node_1", block_type: str = "list") -> TextNode:
    """Create a minimal Stage 2 node for Stage 3 detector tests."""
    return TextNode(
        node_id=node_id,
        text=text,
        metadata={"block_type": block_type},
        file_path="/docs/spec.pdf",
        file_type="pdf",
        page_number=1,
        parent_id="section_1",
    )


class TestNormalizeCandidateText:
    """Tests for candidate text normalization."""

    def test_normalize_candidate_text_compresses_extra_whitespace(self):
        detector = EnumDetector()

        normalized = detector.normalize_candidate_text("1：  低危\n\n2：   中危")

        assert normalized == "1：低危\n2：中危"

    def test_normalize_candidate_text_keeps_enum_delimiters(self):
        detector = EnumDetector()

        normalized = detector.normalize_candidate_text("success:   成功\nfailed： 失败")

        assert "success:" in normalized
        assert "failed：" in normalized


class TestNumericEnumDetection:
    """Tests for numeric enum pattern extraction."""

    def test_detects_chinese_numeric_enum(self):
        detector = EnumDetector()

        items = detector._detect_numeric_enum("1：低危\n2：中危\n3：高危")

        assert items is not None
        assert [(item.key, item.value) for item in items] == [
            ("1", "低危"),
            ("2", "中危"),
            ("3", "高危"),
        ]

    def test_detects_english_numeric_enum(self):
        detector = EnumDetector()

        items = detector._detect_numeric_enum("1: low\n2: medium")

        assert items is not None
        assert [(item.key, item.value) for item in items] == [
            ("1", "low"),
            ("2", "medium"),
        ]

    def test_single_numeric_enum_item_does_not_pass(self):
        detector = EnumDetector()

        items = detector._detect_numeric_enum("1：低危")

        assert items is None


class TestKeyValueEnumDetection:
    """Tests for key-value enum pattern extraction."""

    def test_detects_keyvalue_enum(self):
        detector = EnumDetector()

        items = detector._detect_keyvalue_enum("success: 成功\nfailed: 失败")

        assert items is not None
        assert [(item.key, item.value) for item in items] == [
            ("success", "成功"),
            ("failed", "失败"),
        ]

    def test_single_keyvalue_item_does_not_pass(self):
        detector = EnumDetector()

        items = detector._detect_keyvalue_enum("success: 成功")

        assert items is None


class TestTableEnumDetection:
    """Tests for table-style enum detection."""

    def test_detects_table_enum_with_header_and_multiple_rows(self):
        detector = EnumDetector()

        items = detector._detect_table_enum("value | mapping\n1 | 低危\n2 | 中危")

        assert items is not None
        assert [(item.key, item.value) for item in items] == [
            ("1", "低危"),
            ("2", "中危"),
        ]

    def test_single_table_mapping_row_does_not_pass(self):
        detector = EnumDetector()

        items = detector._detect_table_enum("value | mapping\n1 | 低危")

        assert items is None


class TestShortListEnumDetection:
    """Tests for short-list enum detection."""

    def test_detects_short_list_enum(self):
        detector = EnumDetector()

        items = detector._detect_short_list_enum("普通资产\n重要资产\n核心资产")

        assert items is not None
        assert [(item.key, item.value) for item in items] == [
            ("1", "普通资产"),
            ("2", "重要资产"),
            ("3", "核心资产"),
        ]

    def test_plain_paragraph_is_not_treated_as_short_list(self):
        detector = EnumDetector()

        items = detector._detect_short_list_enum(
            "这是一个普通段落，它只是包含多个词语，但并不是枚举候选。"
        )

        assert items is None


class TestDetectNode:
    """Tests for detect_node integration with current Batch 1 rules."""

    def test_detect_node_returns_enum_candidate_for_numeric_enum(self):
        detector = EnumDetector()
        node = make_node("1：低危\n2：中危\n3：高危")

        candidate = detector.detect_node(node)

        assert isinstance(candidate, EnumCandidate)
        assert candidate.pattern_type == "numeric_enum"
        assert [(item.key, item.value) for item in candidate.items] == [
            ("1", "低危"),
            ("2", "中危"),
            ("3", "高危"),
        ]

    def test_detect_node_returns_enum_candidate_for_keyvalue_enum(self):
        detector = EnumDetector()
        node = make_node("success: 成功\nfailed: 失败")

        candidate = detector.detect_node(node)

        assert isinstance(candidate, EnumCandidate)
        assert candidate.pattern_type == "keyvalue_enum"
        assert [(item.key, item.value) for item in candidate.items] == [
            ("success", "成功"),
            ("failed", "失败"),
        ]

    def test_detect_node_does_not_report_plain_paragraph(self):
        detector = EnumDetector()
        node = make_node(
            "这是普通段落内容，不是枚举候选。",
            block_type="paragraph",
        )

        candidate = detector.detect_node(node)

        assert candidate is None

    def test_detect_node_does_not_misreport_single_table_row(self):
        """A single mapping row should not become a candidate."""
        detector = EnumDetector()
        node = make_node("value | mapping\n1 | 低危", block_type="table")

        candidate = detector.detect_node(node)

        assert candidate is None
