"""Prompt and client-adapter tests for the Stage 4 EnumExtractor."""

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.enum_extractor import EnumExtractor
from src.extraction.extraction_models import EnumExtraction


def make_candidate() -> EnumCandidate:
    """Create a minimal Stage 3 candidate for prompt/extractor tests."""
    return EnumCandidate(
        candidate_id="candidate_prompt_001",
        node_id="node_prompt_1",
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


class TestEnumExtractorPrompt:
    """Tests for prompt stability and client protocol adaptation."""

    def test_build_prompt_stably_contains_candidate_context(self):
        extractor = EnumExtractor()
        candidate = make_candidate()

        prompt = extractor.build_prompt(candidate)

        assert "Prompt Version:" in prompt
        assert "Pattern Type: numeric_enum" in prompt
        assert "Title Hint: 风险等级" in prompt
        assert "Candidate ID: candidate_prompt_001" in prompt
        assert "- 1: 低危" in prompt
        assert "- 2: 中危" in prompt
        assert "Source Text:" in prompt
        assert "风险等级：" in prompt

    def test_extract_candidate_accepts_callable_client_returning_text_dict(self):
        candidate = make_candidate()
        calls = []

        def client(prompt: str):
            calls.append(prompt)
            return {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}

        extractor = EnumExtractor(client=client)

        result = extractor.extract_candidate(candidate)

        assert isinstance(result, EnumExtraction)
        assert result.field == "risk_level"
        assert result.mapping == {"1": "低危", "2": "中危"}
        assert len(calls) == 1
        assert "Pattern Type: numeric_enum" in calls[0]

    def test_extract_candidate_accepts_generate_client_returning_content_dict(self):
        candidate = make_candidate()

        class GenerateClient:
            def __init__(self):
                self.prompts = []

            def generate(self, prompt: str):
                self.prompts.append(prompt)
                return {"content": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}

        client = GenerateClient()
        extractor = EnumExtractor(client=client)

        result = extractor.extract_candidate(candidate)

        assert isinstance(result, EnumExtraction)
        assert result.field == "risk_level"
        assert result.mapping == {"1": "低危", "2": "中危"}
        assert len(client.prompts) == 1
        assert "Title Hint: 风险等级" in client.prompts[0]
