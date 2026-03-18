"""Basic tests for the Stage 4 EnumExtractor skeleton."""

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.enum_extractor import EnumExtractor
from src.extraction.extraction_models import EnumExtraction, ExtractionConfig


def make_candidate() -> EnumCandidate:
    """Create a minimal Stage 3 candidate for extractor tests."""
    return EnumCandidate(
        candidate_id="candidate_001",
        node_id="node_1",
        text="风险等级：\n1：低危\n2：中危",
        pattern_type="numeric_enum",
        items=[
            EnumItem(key="1", value="低危"),
            EnumItem(key="2", value="中危"),
        ],
        page_number=1,
        file_path="/docs/spec.pdf",
        file_type="pdf",
        parent_id="risk_section",
        title_hint="风险等级",
        confidence=0.88,
        metadata={"detector_version": "stage3_v1"},
    )


class TestEnumExtractorBasic:
    """Basic tests for prompt building and empty-client behavior."""

    def test_can_create_enum_extractor_instance(self):
        extractor = EnumExtractor()

        assert isinstance(extractor, EnumExtractor)
        assert extractor.client is None
        assert isinstance(extractor.config, ExtractionConfig)

    def test_build_prompt_contains_candidate_context(self):
        extractor = EnumExtractor()
        candidate = make_candidate()

        prompt = extractor.build_prompt(candidate)

        assert "Title Hint: 风险等级" in prompt
        assert "Pattern Type: numeric_enum" in prompt
        assert "- 1: 低危" in prompt
        assert "- 2: 中危" in prompt
        assert "Source Text:" in prompt
        assert "风险等级：" in prompt

    def test_extract_candidate_returns_none_without_client(self):
        extractor = EnumExtractor(
            client=None,
            config=ExtractionConfig(use_llamaindex_openai_like=False),
        )
        candidate = make_candidate()

        result = extractor.extract_candidate(candidate)

        assert result is None

    def test_extract_collection_keeps_only_non_empty_results(self):
        class DummyExtractor(EnumExtractor):
            def extract_candidate(self, candidate):
                if candidate.candidate_id == "candidate_001":
                    return None
                return EnumExtraction(
                    candidate_id=candidate.candidate_id,
                    field="risk_level",
                    mapping={"1": "低危", "2": "中危"},
                    pattern_type=candidate.pattern_type,
                    source_text=candidate.text,
                    title_hint=candidate.title_hint,
                    confidence=0.82,
                    metadata={"prompt_version": "stage4_v1"},
                )

        extractor = DummyExtractor()
        first = make_candidate()
        second = make_candidate()
        second.candidate_id = "candidate_002"

        results = extractor.extract_collection([first, second])

        assert len(results) == 1
        assert isinstance(results[0], EnumExtraction)
        assert results[0].candidate_id == "candidate_002"
        assert results[0].field == "risk_level"
