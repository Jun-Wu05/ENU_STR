"""Integration tests for the Stage 4 extraction pipeline."""

from src.detection.enum_detector import EnumDetector
from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.enum_extractor import EnumExtractor
from src.ingestion.cleaner import TextCleaner
from src.ingestion.document_models import Page, ParsedDocument
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.structure_splitter import StructureSplitter


def make_candidates() -> list[EnumCandidate]:
    """Create a minimal candidate list for direct Stage 4 integration tests."""
    return [
        EnumCandidate(
            candidate_id="candidate_stage4_001",
            node_id="node_stage4_1",
            text="风险等级：\n1：低危\n2：中危",
            pattern_type="numeric_enum",
            items=[EnumItem(key="1", value="低危"), EnumItem(key="2", value="中危")],
            page_number=1,
            file_path="/docs/spec.pdf",
            file_type="pdf",
            parent_id="risk_section",
            title_hint="风险等级",
            confidence=0.88,
            metadata={"detector_version": "stage3_v1"},
        ),
        EnumCandidate(
            candidate_id="candidate_stage4_002",
            node_id="node_stage4_2",
            text="状态说明\nsuccess: 成功\nfailed: 失败",
            pattern_type="keyvalue_enum",
            items=[EnumItem(key="success", value="成功"), EnumItem(key="failed", value="失败")],
            page_number=2,
            file_path="/docs/spec.pdf",
            file_type="pdf",
            parent_id="status_section",
            title_hint="状态说明",
            confidence=0.76,
            metadata={"detector_version": "stage3_v1"},
        ),
    ]


class FakeClient:
    """Simple fake client that returns deterministic JSON payloads."""

    def __call__(self, prompt: str):
        if "candidate_stage4_001" in prompt or "风险等级" in prompt:
            return {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}
        if "candidate_stage4_002" in prompt or "状态说明" in prompt:
            return {"text": '{"field":"status","mapping":{"success":"成功","failed":"失败"}}'}
        return {"text": '{"field":"unknown_field","mapping":{"1":"A","2":"B"}}'}


class TestStage4Pipeline:
    """End-to-end tests from Stage 3 candidates into Stage 4 extractions."""

    def test_extract_collection_from_constructed_candidates(self):
        extractor = EnumExtractor(client=FakeClient())

        results = extractor.extract_collection(make_candidates())

        assert len(results) == 2
        assert [result.field for result in results] == ["risk_level", "status"]
        assert all(len(result.mapping) >= 2 for result in results)
        assert all(result.title_hint for result in results)
        assert all(0.0 <= result.confidence <= 1.0 for result in results)
        assert all(result.metadata for result in results)

    def test_stage3_to_stage4_pipeline_with_fake_client(self):
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                Page(page_number=1, text="HEADER\n风险等级：\n1：低危\n2：中危"),
                Page(page_number=2, text="HEADER\n普通说明段落\n这里没有枚举内容\nPage 2/2"),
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
        extractor = EnumExtractor(client=FakeClient())

        results = extractor.extract_collection(candidates)

        assert results
        assert all(len(result.mapping) >= 2 for result in results)
        assert all(result.pattern_type for result in results)
        assert all(result.title_hint is not None for result in results)
        assert all(0.0 <= result.confidence <= 1.0 for result in results)
        assert all(result.metadata for result in results)
