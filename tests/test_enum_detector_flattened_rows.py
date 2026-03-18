"""Tests for flattened table-row enum detection and schema-row filtering."""

from src.detection.enum_detector import EnumDetector
from src.ingestion.node_models import NodeCollection, TextNode


def make_node(text: str, *, node_id: str, title: str) -> TextNode:
    """Create a minimal Stage 2 node for flattened-row detector tests."""
    return TextNode(
        node_id=node_id,
        text=text,
        metadata={"block_type": "table", "block_types": ["table"], "title": title},
        file_path="/docs/spec.pdf",
        file_type="pdf",
        page_number=1,
        parent_id="section_1",
    )


class TestFlattenedTableRowEnums:
    """Regression coverage for flattened table-row style enum sections."""

    def test_detect_collection_keeps_event_level_and_event_state_rows(self):
        detector = EnumDetector()
        collection = NodeCollection(
            nodes=[
                make_node(
                    "\n".join(
                        [
                            "host_id int 资产唯一标识符 190",
                            "event_name string 事件名称 WebShell",
                            "event_level string 事件等级 nil / low / medium / high / critical",
                            "event_state string 事件状态 risky / ignored / processed",
                            "event_create_time timestamp 事件创建时间 2022-01-11 11:19:26",
                        ]
                    ),
                    node_id="flat_level",
                    title="蜜罐诱捕",
                ),
            ],
            file_path="/docs/spec.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)

        assert len(candidates) == 2
        assert {candidate.title_hint for candidate in candidates} == {
            "event_level",
            "event_state",
        }
        assert any(
            candidate.pattern_type == "schema_row_enum"
            and [item.value for item in candidate.items] == [
                "nil",
                "low",
                "medium",
                "high",
                "critical",
            ]
            for candidate in candidates
        )
        assert any(
            candidate.pattern_type == "schema_row_enum"
            and [item.value for item in candidate.items] == [
                "risky",
                "ignored",
                "processed",
            ]
            for candidate in candidates
        )

    def test_schema_row_does_not_become_enum_candidate(self):
        detector = EnumDetector()
        node = make_node(
            "\n".join(
                [
                    "event_level string 事件等级 版本 1.0 日期 2020-05-25",
                    "event_create_time timestamp 事件创建时间 2022-01-11 11:19:26",
                ]
            ),
            node_id="schema_row",
            title="Schema 行",
        )

        candidates = detector.detect_collection(
            NodeCollection(nodes=[node], file_path="/docs/spec.pdf", file_type="pdf")
        )

        assert candidates == []
