"""End-to-end tests for the Stage 2 pipeline."""

from src.ingestion.cleaner import TextCleaner
from src.ingestion.document_models import Page, ParsedDocument
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.node_models import NodeCollection
from src.ingestion.structure_splitter import StructureSplitter


class TestStage2Pipeline:
    """Integration tests across cleaner, layout analysis, and splitting."""

    def test_stage2_pipeline_produces_nonempty_nodes_with_metadata(self):
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(page_number=1, text="HEADER\n风险等级:\n1：低危\n2：中危"),
                Page(page_number=2, text="HEADER\n处理建议:\n立即处置\nPage 2/2"),
            ],
        )

        cleaner = TextCleaner()
        cleaned = cleaner.clean_document(parsed)
        analyzer = LayoutAnalyzer()
        layout = analyzer.analyze_document(cleaned)
        splitter = StructureSplitter(chunk_size=200, chunk_overlap=0, min_chunk_size=1)
        nodes = splitter.split_document(layout)

        assert isinstance(nodes, NodeCollection)
        assert nodes.nodes
        assert all(node.file_path == "/docs/spec.pdf" for node in nodes.nodes)
        assert all(node.file_type == "pdf" for node in nodes.nodes)
        assert all(node.page_number is not None for node in nodes.nodes)

    def test_stage2_pipeline_keeps_key_enum_text_in_output_nodes(self):
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(
                    page_number=1,
                    text="HEADER\n风险等级:\n1：低危\n2：中危\n3：高危",
                ),
            ],
        )

        cleaner = TextCleaner()
        cleaned = cleaner.clean_document(parsed)
        analyzer = LayoutAnalyzer()
        layout = analyzer.analyze_document(cleaned)
        splitter = StructureSplitter(chunk_size=200, chunk_overlap=0, min_chunk_size=1)
        nodes = splitter.split_document(layout)
        combined_text = "\n".join(node.text for node in nodes.nodes)

        assert "风险等级" in combined_text
        assert "1：低危" in combined_text
        assert "2：中危" in combined_text
        assert "3：高危" in combined_text
