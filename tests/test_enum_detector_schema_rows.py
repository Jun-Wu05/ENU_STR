"""Regression tests for flattened schema-row enum detection."""

from src.detection.enum_detector import EnumDetector
from src.ingestion.node_models import NodeCollection, TextNode


def make_schema_node(text: str) -> TextNode:
    return TextNode(
        node_id="schema_node",
        text=text,
        metadata={"block_type": "paragraph"},
        file_path="data/word_long.pdf",
        file_type="pdf",
        page_number=32,
        parent_id="page_32",
    )


class TestEnumDetectorSchemaRows:
    """Coverage for flattened table/schema rows in long PDFs."""

    def test_detects_multiple_schema_row_enums_from_one_node(self):
        detector = EnumDetector()
        node = make_schema_node(
            "\n".join(
                [
                    "host_id int 资产唯一标识符 190",
                    "event_level string 事件等级 nil / low / medium / high / critical",
                    "event_state string 事件状态 risky / ignored / processed",
                    "event_create_time timestamp 事件创建时间 2022-01-11 11:19:26",
                ]
            )
        )
        collection = NodeCollection(
            nodes=[node],
            file_path="data/word_long.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)
        titles = {candidate.title_hint for candidate in candidates}
        pattern_types = {candidate.pattern_type for candidate in candidates}

        assert len(candidates) >= 2
        assert "event_level" in titles
        assert "event_state" in titles
        assert "schema_row_enum" in pattern_types
        assert any(
            [item.value for item in candidate.items] == ["nil", "low", "medium", "high", "critical"]
            for candidate in candidates
        )
        assert any(
            [item.value for item in candidate.items] == ["risky", "ignored", "processed"]
            for candidate in candidates
        )
