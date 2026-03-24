"""Tests for Stage 4 extraction data models."""

from src.config import DEFAULT_OPENAILIKE_ENDPOINT
from src.extraction.extraction_models import EnumExtraction, ExtractionConfig


class TestEnumExtraction:
    """Tests for the Stage 4 extraction result model."""

    def test_can_create_enum_extraction_and_preserve_fields(self):
        extraction = EnumExtraction(
            candidate_id="candidate_001",
            field="risk_level",
            mapping={"1": "低危", "2": "中危"},
            pattern_type="numeric_enum",
            source_text="风险等级：\n1：低危\n2：中危",
            title_hint="风险等级",
            confidence=0.91,
            metadata={"prompt_version": "stage4_v1"},
        )

        assert extraction.candidate_id == "candidate_001"
        assert extraction.field == "risk_level"
        assert extraction.mapping == {"1": "低危", "2": "中危"}
        assert extraction.pattern_type == "numeric_enum"
        assert extraction.source_text == "风险等级：\n1：低危\n2：中危"
        assert extraction.title_hint == "风险等级"
        assert extraction.confidence == 0.91
        assert extraction.metadata == {"prompt_version": "stage4_v1"}


class TestExtractionConfig:
    """Tests for extraction runtime configuration."""

    def test_default_values_are_available(self, monkeypatch):
        monkeypatch.delenv("ENU_LLM_API_KEY", raising=False)
        monkeypatch.delenv("ENU_LLM_API_KEY_NVIDIA", raising=False)

        config = ExtractionConfig()

        assert config.api_base == DEFAULT_OPENAILIKE_ENDPOINT.api_base
        assert config.api_key == ""
        assert config.model_name == DEFAULT_OPENAILIKE_ENDPOINT.model_name
        assert config.use_llamaindex_openai_like is True
        assert config.min_mapping_size == 2
        assert config.prompt_version == "stage4_v1"
        assert len(config.llm_routes) >= 1

    def test_custom_values_override_defaults(self):
        config = ExtractionConfig(
            api_base="https://example.test/v1",
            api_key="test-key",
            model_name="gpt-test",
            min_mapping_size=3,
            prompt_version="stage4_custom",
        )

        assert config.api_base == "https://example.test/v1"
        assert config.api_key == "test-key"
        assert config.model_name == "gpt-test"
        assert config.min_mapping_size == 3
        assert config.prompt_version == "stage4_custom"

    def test_environment_defaults_are_loaded(self, monkeypatch):
        monkeypatch.setenv("ENU_LLM_API_KEY", "env-key")
        monkeypatch.setenv("ENU_LLM_API_KEY_NVIDIA", "env-nvidia-key")

        config = ExtractionConfig()

        assert config.api_base == DEFAULT_OPENAILIKE_ENDPOINT.api_base
        assert config.api_key == "env-key"
        assert config.model_name == DEFAULT_OPENAILIKE_ENDPOINT.model_name
