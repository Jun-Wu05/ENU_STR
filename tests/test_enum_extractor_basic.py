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

    def test_extract_candidate_uses_rule_fallback_without_client(self):
        extractor = EnumExtractor(
            client=None,
            config=ExtractionConfig(use_llamaindex_openai_like=False),
        )
        candidate = make_candidate()

        result = extractor.extract_candidate(candidate)

        assert result is not None
        assert result.field == "风险等级"
        assert result.mapping == {"1": "低危", "2": "中危"}
        assert result.metadata["fallback_reason"] == "llm_unavailable_or_failed"
        assert result.metadata["extraction_mode"] == "rule_fallback"

    def test_extract_candidate_uses_rule_fallback_for_identity_schema_row_response(self):
        candidate = EnumCandidate(
            candidate_id="candidate_schema_1",
            node_id="node_schema_1",
            text="event_state string 事件状态 risky / ignored / processed",
            pattern_type="schema_row_enum",
            items=[
                EnumItem(key="1", value="risky"),
                EnumItem(key="2", value="ignored"),
                EnumItem(key="3", value="processed"),
            ],
            page_number=1,
            file_path="/docs/spec.docx",
            file_type="docx",
            parent_id="schema_section",
            title_hint="event_state",
            confidence=0.84,
            metadata={"detector_version": "stage3_v1"},
        )

        def identity_client(_prompt: str):
            return {
                "text": (
                    '{"field":"event_state","mapping":{'
                    '"risky":"risky","ignored":"ignored","processed":"processed"}}'
                )
            }

        extractor = EnumExtractor(client=identity_client)

        result = extractor.extract_candidate(candidate)

        assert result is not None
        assert result.field == "event_state"
        assert result.mapping == {"1": "risky", "2": "ignored", "3": "processed"}
        assert result.metadata["fallback_reason"] == "llm_mapping_identity_fallback"
        assert result.metadata["extraction_mode"] == "rule_fallback"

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
