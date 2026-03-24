"""Minimal schema-row filtering regression tests for Stage 3 detection."""

from src.detection.enum_detector import EnumDetector
from src.ingestion.node_models import TextNode


class TestSchemaRowFiltering:
    """Ensure obvious schema/example rows do not become enum candidates."""

    def test_rejects_schema_row_with_version_and_date_examples(self):
        detector = EnumDetector()
        node = TextNode(
            node_id="schema_row_1",
            text="event_level string 事件等级 版本 1.0 日期 2020-05-25",
            metadata={"block_type": "table", "block_types": ["table"], "title": "Schema 行"},
            file_path="/docs/spec.pdf",
            file_type="pdf",
            page_number=1,
            parent_id="section_schema",
        )

        assert detector.detect_node(node) is None
