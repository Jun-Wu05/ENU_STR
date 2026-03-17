"""Tests for Stage 3 enum detection data models."""

from src.detection.enum_models import DetectionConfig, EnumCandidate, EnumItem


class TestEnumItem:
    """Tests for the detected enum item model."""

    def test_can_create_enum_item(self):
        item = EnumItem(key="1", value="低危")

        assert isinstance(item, EnumItem)
        assert item.key == "1"
        assert item.value == "低危"


class TestEnumCandidate:
    """Tests for the detected enum candidate model."""

    def test_can_create_enum_candidate_and_preserve_fields(self):
        items = [
            EnumItem(key="1", value="低危"),
            EnumItem(key="2", value="中危"),
        ]
        metadata = {
            "block_type": "list",
            "block_types": ["title", "list"],
            "source_block_ids": ["page_1_block_0", "page_1_block_1"],
            "match_count": 2,
            "detector_version": "stage3_v1",
        }

        candidate = EnumCandidate(
            candidate_id="cand_001",
            node_id="node_1_0_abcd1234",
            text="风险等级：\n1：低危\n2：中危",
            pattern_type="numeric_enum",
            items=items,
            page_number=1,
            file_path="/docs/spec.pdf",
            file_type="pdf",
            parent_id="section_1",
            title_hint="风险等级",
            confidence=0.92,
            metadata=metadata,
        )

        assert isinstance(candidate, EnumCandidate)
        assert candidate.candidate_id == "cand_001"
        assert candidate.node_id == "node_1_0_abcd1234"
        assert candidate.text == "风险等级：\n1：低危\n2：中危"
        assert candidate.pattern_type == "numeric_enum"
        assert candidate.items == items
        assert candidate.page_number == 1
        assert candidate.file_path == "/docs/spec.pdf"
        assert candidate.file_type == "pdf"
        assert candidate.parent_id == "section_1"
        assert candidate.title_hint == "风险等级"
        assert candidate.confidence == 0.92
        assert candidate.metadata == metadata

    def test_default_metadata_and_optional_fields_are_available(self):
        candidate = EnumCandidate(
            candidate_id="cand_002",
            node_id="node_2_0_efgh5678",
            text="success：成功\nfailed：失败",
            pattern_type="keyvalue_enum",
            items=[
                EnumItem(key="success", value="成功"),
                EnumItem(key="failed", value="失败"),
            ],
        )

        assert candidate.page_number is None
        assert candidate.file_path is None
        assert candidate.file_type is None
        assert candidate.parent_id is None
        assert candidate.title_hint is None
        assert candidate.confidence == 0.0
        assert candidate.metadata == {}


class TestDetectionConfig:
    """Tests for detection configuration values."""

    def test_default_values_are_correct(self):
        config = DetectionConfig()

        assert config.min_item_count == 2
        assert config.min_confidence == 0.0
        assert config.detector_version == "stage3_v1"

    def test_custom_values_override_defaults(self):
        config = DetectionConfig(
            min_item_count=3,
            min_confidence=0.65,
            detector_version="stage3_test",
        )

        assert config.min_item_count == 3
        assert config.min_confidence == 0.65
        assert config.detector_version == "stage3_test"
