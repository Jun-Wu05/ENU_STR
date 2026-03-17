"""Tests for Stage 3 EnumDetector collection behavior."""

import json

from src.detection.enum_detector import EnumDetector
from src.detection.enum_models import EnumCandidate
from src.detection.enum_models import DetectionConfig
from src.ingestion.node_models import NodeCollection, TextNode


def make_node_collection(*nodes: TextNode) -> NodeCollection:
    """Create a minimal node collection for detector tests."""
    return NodeCollection(
        nodes=list(nodes),
        file_path="/docs/spec.pdf",
        file_type="pdf",
    )


class TestEnumDetectorCollection:
    """Collection-level tests that follow the current Batch 1 behavior."""

    def test_can_create_enum_detector_instance(self):
        detector = EnumDetector()

        assert isinstance(detector, EnumDetector)
        assert detector.config is not None

    def test_detect_node_returns_candidate_for_numeric_enum(self):
        detector = EnumDetector()
        node = TextNode(
            node_id="node_1",
            text="1：低危\n2：中危",
            metadata={"block_type": "list"},
            page_number=1,
            file_path="/docs/spec.pdf",
            file_type="pdf",
        )

        result = detector.detect_node(node)

        assert isinstance(result, EnumCandidate)
        assert result.pattern_type == "numeric_enum"
        assert result.node_id == "node_1"
        assert [(item.key, item.value) for item in result.items] == [
            ("1", "低危"),
            ("2", "中危"),
        ]

    def test_detect_collection_accepts_empty_node_collection_and_returns_empty_list(self):
        detector = EnumDetector()
        collection = make_node_collection()

        result = detector.detect_collection(collection)

        assert result == []

    def test_detect_collection_returns_only_detected_candidates(self):
        detector = EnumDetector()
        collection = make_node_collection(
            TextNode(
                node_id="node_1",
                text="1：低危\n2：中危",
                metadata={"block_type": "list"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            ),
            TextNode(
                node_id="node_2",
                text="success: 成功\nfailed: 失败",
                metadata={"block_type": "list"},
                page_number=2,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            ),
            TextNode(
                node_id="node_3",
                text="普通段落内容",
                metadata={"block_type": "paragraph"},
                page_number=3,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            ),
        )

        result = detector.detect_collection(collection)

        assert len(result) == 2
        assert [candidate.node_id for candidate in result] == ["node_1", "node_2"]
        assert [candidate.pattern_type for candidate in result] == [
            "numeric_enum",
            "keyvalue_enum",
        ]

    def test_detect_collection_accepts_node_collection_instance(self):
        detector = EnumDetector()
        collection = make_node_collection(
            TextNode(node_id="node_1", text="sample text"),
        )

        result = detector.detect_collection(collection)

        assert isinstance(collection, NodeCollection)
        assert isinstance(result, list)

    def test_detect_collection_filters_low_confidence_candidates(self):
        detector = EnumDetector(config=DetectionConfig(min_confidence=0.9))
        collection = make_node_collection(
            TextNode(
                node_id="node_1",
                text="1：低危\n2：中危",
                metadata={"block_type": "list"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            ),
        )

        result = detector.detect_collection(collection)

        assert result == []

    def test_detect_collection_deduplicates_repeated_candidates(self):
        detector = EnumDetector()
        collection = make_node_collection(
            TextNode(
                node_id="node_1",
                text="1：低危\n2：中危",
                metadata={"block_type": "list"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            ),
            TextNode(
                node_id="node_1_dup",
                text="1：低危\n2：中危",
                metadata={"block_type": "list"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            ),
        )

        result = detector.detect_collection(collection)

        assert len(result) == 1

    def test_detect_collection_keeps_same_mapping_when_context_differs(self):
        detector = EnumDetector()
        collection = make_node_collection(
            TextNode(
                node_id="node_1",
                text="1：低危\n2：中危",
                metadata={"block_type": "list", "title": "风险等级"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
                parent_id="risk_section",
            ),
            TextNode(
                node_id="node_2",
                text="1：低危\n2：中危",
                metadata={"block_type": "list", "title": "告警等级"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
                parent_id="alert_section",
            ),
        )

        result = detector.detect_collection(collection)

        assert len(result) == 2
        assert {candidate.title_hint for candidate in result} == {"风险等级", "告警等级"}
        assert {candidate.parent_id for candidate in result} == {"risk_section", "alert_section"}

    def test_detect_node_supports_all_four_rule_entries(self):
        detector = EnumDetector()
        numeric = detector.detect_node(
            TextNode(
                node_id="node_numeric",
                text="1：低危\n2：中危",
                metadata={"block_type": "list"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            )
        )
        keyvalue = detector.detect_node(
            TextNode(
                node_id="node_keyvalue",
                text="success: 成功\nfailed: 失败",
                metadata={"block_type": "list"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            )
        )
        table = detector.detect_node(
            TextNode(
                node_id="node_table",
                text="value | mapping\n1 | 低危\n2 | 中危",
                metadata={"block_type": "table", "block_types": ["table"]},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            )
        )
        short_list = detector.detect_node(
            TextNode(
                node_id="node_short_list",
                text="普通资产\n重要资产\n核心资产",
                metadata={"block_type": "list", "block_types": ["list"]},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
            )
        )

        assert numeric is not None and numeric.pattern_type == "numeric_enum"
        assert keyvalue is not None and keyvalue.pattern_type == "keyvalue_enum"
        assert table is not None and table.pattern_type == "table_enum"
        assert short_list is not None and short_list.pattern_type == "short_list_enum"

    def test_save_candidates_writes_json_artifact(self, tmp_path):
        detector = EnumDetector()
        candidates = detector.detect_collection(
            make_node_collection(
                TextNode(
                    node_id="node_1",
                    text="1：低危\n2：中危",
                    metadata={"block_type": "list", "title": "风险等级"},
                    page_number=1,
                    file_path="/docs/spec.pdf",
                    file_type="pdf",
                )
            )
        )
        output_path = tmp_path / "enum_candidates.json"

        detector.save_candidates(candidates, output_path)

        saved = json.loads(output_path.read_text(encoding="utf-8"))
        assert isinstance(saved, list)
        assert len(saved) == 1
        assert saved[0]["pattern_type"] == "numeric_enum"
        assert saved[0]["items"][0]["key"] == "1"
