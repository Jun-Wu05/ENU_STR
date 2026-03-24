"""Tests for default LlamaIndex OpenAILike integration in Stage 4."""

from unittest.mock import patch

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.enum_extractor import EnumExtractor
from src.extraction.extraction_models import EnumExtraction, ExtractionConfig


def make_candidate() -> EnumCandidate:
    """Create a minimal Stage 3 candidate for LlamaIndex integration tests."""
    return EnumCandidate(
        candidate_id="candidate_llama_001",
        node_id="node_llama_1",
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


class TestEnumExtractorLlamaIndex:
    """Tests for default routed OpenAILike creation and prompt invocation."""

    def test_extract_candidate_records_selected_provider_metadata(self):
        candidate = make_candidate()

        class RoutedStub:
            selected_endpoint_name = "backup_provider"
            selected_api_base = "https://backup.example.test/v1"
            selected_model_name = "backup-model"
            selected_priority = 50
            selected_timeout = 30.0
            selected_max_retries = 1

            def complete_with_validation(self, prompt, validator=None):
                return '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'

        extractor = EnumExtractor(client=None, llm=RoutedStub())

        result = extractor.extract_candidate(candidate)

        assert isinstance(result, EnumExtraction)
        assert result.metadata["llm_backend"] == "backup_provider"
        assert result.metadata["extractor_model"] == "backup-model"
        assert result.metadata["extractor_api_base"] == "https://backup.example.test/v1"
        assert result.metadata["llm_provider_priority"] == 50
        assert result.metadata["llm_provider_timeout"] == 30.0
        assert result.metadata["llm_provider_max_retries"] == 1

    @patch("src.extraction.enum_extractor.build_routed_openailike")
    def test_creates_default_routed_openailike_from_config_and_calls_complete_with_validation(
        self,
        mock_builder,
    ):
        candidate = make_candidate()
        llm_instance = mock_builder.return_value
        llm_instance.complete_with_validation.return_value = type(
            "LLMResponse",
            (),
            {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'},
        )()
        config = ExtractionConfig(
            api_base="https://llm.example.test/v1",
            api_key="test-key",
            model_name="test-model",
        )

        extractor = EnumExtractor(client=None, config=config)
        result = extractor.extract_candidate(candidate)

        mock_builder.assert_called_once_with(
            api_key="test-key",
            endpoints=config.llm_routes,
            is_chat_model=True,
            is_function_calling_model=False,
            context_window=16384,
            max_tokens=1024,
            temperature=0.0,
        )
        llm_instance.complete_with_validation.assert_called_once()
        prompt = llm_instance.complete_with_validation.call_args.args[0]
        assert "Title Hint: 风险等级" in prompt
        assert "Pattern Type: numeric_enum" in prompt
        assert isinstance(result, EnumExtraction)
        assert result.field == "risk_level"

    @patch("src.extraction.enum_extractor.build_routed_openailike")
    def test_does_not_create_default_routed_openailike_when_client_is_explicit(self, mock_builder):
        candidate = make_candidate()
        calls = []

        def client(prompt: str):
            calls.append(prompt)
            return {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}

        config = ExtractionConfig(
            api_base="https://llm.example.test/v1",
            api_key="test-key",
            model_name="test-model",
        )
        extractor = EnumExtractor(client=client, config=config)
        result = extractor.extract_candidate(candidate)

        mock_builder.assert_not_called()
        assert len(calls) == 1
        assert isinstance(result, EnumExtraction)
