"""End-to-end tests for Stage 3 enum candidate detection."""

from src.detection.enum_detector import EnumDetector
from src.ingestion.cleaner import TextCleaner
from src.ingestion.document_models import Page, ParsedDocument
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.node_models import NodeCollection, TextNode
from src.ingestion.structure_splitter import StructureSplitter


def make_collection() -> NodeCollection:
    """Create a mixed node collection for direct Stage 3 tests."""
    return NodeCollection(
        nodes=[
            TextNode(
                node_id="node_numeric",
                text="风险等级：\n1：低危\n2：中危\n3：高危",
                metadata={"block_type": "list", "title": "风险等级"},
                page_number=1,
                file_path="/docs/spec.pdf",
                file_type="pdf",
                parent_id="risk_section",
            ),
            TextNode(
                node_id="node_keyvalue",
                text="状态说明\nsuccess: 成功\nfailed: 失败",
                metadata={"block_type": "list", "title": "状态说明"},
                page_number=2,
                file_path="/docs/spec.pdf",
                file_type="pdf",
                parent_id="status_section",
            ),
            TextNode(
                node_id="node_table",
                text="value | mapping\n1 | 低危\n2 | 中危",
                metadata={"block_type": "table", "block_types": ["table"], "title": "风险等级表"},
                page_number=3,
                file_path="/docs/spec.pdf",
                file_type="pdf",
                parent_id="table_section",
            ),
            TextNode(
                node_id="node_plain",
                text="这是普通段落内容，不应该被误报。",
                metadata={"block_type": "paragraph"},
                page_number=4,
                file_path="/docs/spec.pdf",
                file_type="pdf",
                parent_id="plain_section",
            ),
        ],
        file_path="/docs/spec.pdf",
        file_type="pdf",
    )


class TestStage3Pipeline:
    """Integration tests for Stage 3 candidate detection."""

    def test_detect_collection_from_node_collection_returns_nonempty_candidates(self):
        detector = EnumDetector()

        candidates = detector.detect_collection(make_collection())

        assert candidates
        assert all(len(candidate.items) >= 2 for candidate in candidates)
        assert all(candidate.title_hint for candidate in candidates)
        assert all(0.0 <= candidate.confidence <= 1.0 for candidate in candidates)
        assert all(candidate.metadata for candidate in candidates)
        assert {candidate.pattern_type for candidate in candidates} >= {
            "numeric_enum",
            "keyvalue_enum",
            "table_enum",
        }
        assert all(candidate.node_id != "node_plain" for candidate in candidates)

    def test_stage2_to_stage3_pipeline_produces_candidates_without_false_paragraph_hits(self):
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(
                    page_number=1,
                    text="HEADER\n风险等级：\n1：低危\n2：中危\n3：高危",
                ),
                Page(
                    page_number=2,
                    text="HEADER\n普通说明段落\n这里没有枚举内容\nPage 2/2",
                ),
            ],
        )

        cleaner = TextCleaner()
        cleaned = cleaner.clean_document(parsed)
        analyzer = LayoutAnalyzer()
        layout = analyzer.analyze_document(cleaned)
        splitter = StructureSplitter(chunk_size=200, chunk_overlap=0, min_chunk_size=1)
        nodes = splitter.split_document(layout)
        detector = EnumDetector()

        candidates = detector.detect_collection(nodes)

        assert candidates
        assert all(len(candidate.items) >= 2 for candidate in candidates)
        assert all(candidate.metadata for candidate in candidates)
        assert any("1：低危" in candidate.text for candidate in candidates)
        assert all("普通说明段落" not in candidate.text for candidate in candidates)
