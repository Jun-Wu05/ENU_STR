"""Tests for Stage 3 Batch 2 scoring, title hints, and filtering helpers."""

from src.detection.enum_detector import EnumDetector
from src.detection.enum_models import DetectionConfig, EnumItem
from src.ingestion.node_models import TextNode


def make_node(text: str, metadata: dict | None = None) -> TextNode:
    """Create a minimal node for Stage 3 scoring tests."""
    return TextNode(
        node_id="node_score_1",
        text=text,
        metadata=metadata or {"block_type": "list"},
        file_path="/docs/spec.pdf",
        file_type="pdf",
        page_number=1,
        parent_id="section_1",
    )


class TestTitleHintExtraction:
    """Tests for title hint extraction behavior."""

    def test_extract_title_hint_prefers_metadata_title(self):
        detector = EnumDetector()
        node = make_node(
            "风险等级：\n1：低危\n2：中危",
            metadata={"title": "风险等级", "block_type": "list"},
        )

        title_hint = detector._extract_title_hint(node)

        assert title_hint == "风险等级"

    def test_extract_title_hint_falls_back_to_first_line(self):
        detector = EnumDetector()
        node = make_node(
            "风险等级：\n1：低危\n2：中危",
            metadata={"block_type": "list"},
        )

        title_hint = detector._extract_title_hint(node)

        assert title_hint == "风险等级："

    def test_extract_title_hint_does_not_use_numeric_enum_line_as_title(self):
        detector = EnumDetector()
        node = make_node(
            "1：低危\n2：中危",
            metadata={"block_type": "list"},
        )

        title_hint = detector._extract_title_hint(node)

        assert title_hint is None

    def test_extract_title_hint_does_not_use_keyvalue_enum_line_as_title(self):
        detector = EnumDetector()
        node = make_node(
            "success: 成功\nfailed: 失败",
            metadata={"block_type": "list"},
        )

        title_hint = detector._extract_title_hint(node)

        assert title_hint is None


class TestCandidateScoring:
    """Tests for confidence scoring behavior."""

    def test_score_candidate_is_between_zero_and_one(self):
        detector = EnumDetector()
        node = make_node("1：低危\n2：中危", metadata={"title": "风险等级", "block_type": "list"})
        items = [EnumItem(key="1", value="低危"), EnumItem(key="2", value="中危")]

        score = detector._score_candidate(node, items, "numeric_enum")

        assert 0.0 <= score <= 1.0


class TestFilteringRules:
    """Tests for candidate filtering behavior."""

    def test_filter_rejects_items_with_empty_key_or_value(self):
        detector = EnumDetector()

        filtered = detector._filter_items(
            [
                EnumItem(key="1", value="低危"),
                EnumItem(key="", value="中危"),
                EnumItem(key="3", value=""),
            ]
        )

        assert [(item.key, item.value) for item in filtered] == [("1", "低危")]

    def test_filter_rejects_candidates_below_min_confidence(self):
        detector = EnumDetector(config=DetectionConfig(min_confidence=0.95))

        keep = detector._passes_filters(
            items=[EnumItem(key="1", value="低危"), EnumItem(key="2", value="中危")],
            confidence=0.85,
        )

        assert keep is False

    def test_filter_rejects_candidates_with_too_few_items(self):
        detector = EnumDetector()

        keep = detector._passes_filters(
            items=[EnumItem(key="1", value="低危")],
            confidence=0.99,
        )

        assert keep is False
