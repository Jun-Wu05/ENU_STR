"""Tests for centralized LlamaIndex/OpenAILike configuration."""

import os

from src.config import OpenAILikeConfig, load_openailike_config, load_project_environment
from src.extraction.extraction_models import ExtractionConfig
from src.workflow.document_workflow import DocumentWorkflow
from src.workflow.workflow_config import WorkflowConfig


class TestCentralConfig:
    """Tests for the shared OpenAILike configuration source."""

    @staticmethod
    def _clear_llm_env() -> None:
        os.environ.pop("ENU_LLM_API_BASE", None)
        os.environ.pop("ENU_LLM_API_KEY", None)
        os.environ.pop("ENU_LLM_MODEL", None)

    def test_load_project_environment_reads_root_dotenv(self, monkeypatch, tmp_path):
        dotenv_file = tmp_path / ".env"
        dotenv_file.write_text(
            "\n".join(
                [
                    "ENU_LLM_API_BASE=https://dotenv.example.test/v1",
                    "ENU_LLM_API_KEY=dotenv-key",
                    "ENU_LLM_MODEL=dotenv-model",
                ]
            ),
            encoding="utf-8",
        )
        monkeypatch.delenv("ENU_LLM_API_BASE", raising=False)
        monkeypatch.delenv("ENU_LLM_API_KEY", raising=False)
        monkeypatch.delenv("ENU_LLM_MODEL", raising=False)

        loaded = load_project_environment(dotenv_path=dotenv_file)
        config = load_openailike_config()

        try:
            assert loaded is True
            assert config.api_base == "https://dotenv.example.test/v1"
            assert config.api_key == "dotenv-key"
            assert config.model_name == "dotenv-model"
        finally:
            self._clear_llm_env()

    def test_real_environment_overrides_dotenv_values(self, monkeypatch, tmp_path):
        dotenv_file = tmp_path / ".env"
        dotenv_file.write_text(
            "\n".join(
                [
                    "ENU_LLM_API_BASE=https://dotenv.example.test/v1",
                    "ENU_LLM_API_KEY=dotenv-key",
                    "ENU_LLM_MODEL=dotenv-model",
                ]
            ),
            encoding="utf-8",
        )
        monkeypatch.setenv("ENU_LLM_API_BASE", "https://env.example.test/v1")
        monkeypatch.setenv("ENU_LLM_API_KEY", "env-key")
        monkeypatch.setenv("ENU_LLM_MODEL", "env-model")

        loaded = load_project_environment(dotenv_path=dotenv_file)
        config = load_openailike_config()

        try:
            assert loaded is True
            assert config.api_base == "https://env.example.test/v1"
            assert config.api_key == "env-key"
            assert config.model_name == "env-model"
        finally:
            self._clear_llm_env()

    def test_load_openailike_config_uses_defaults_when_env_is_missing(self, monkeypatch):
        monkeypatch.delenv("ENU_LLM_API_BASE", raising=False)
        monkeypatch.delenv("ENU_LLM_API_KEY", raising=False)
        monkeypatch.delenv("ENU_LLM_MODEL", raising=False)

        config = load_openailike_config()

        assert isinstance(config, OpenAILikeConfig)
        assert config.api_base == ""
        assert config.api_key == ""
        assert config.model_name == "openai-like-model"
        assert config.is_chat_model is True
        assert config.is_function_calling_model is False
        assert config.use_llamaindex_openai_like is True

    def test_load_openailike_config_reads_environment(self, monkeypatch):
        monkeypatch.setenv("ENU_LLM_API_BASE", "https://llm.example.test/v1")
        monkeypatch.setenv("ENU_LLM_API_KEY", "env-key")
        monkeypatch.setenv("ENU_LLM_MODEL", "env-model")

        config = load_openailike_config()

        assert isinstance(config, OpenAILikeConfig)
        assert config.api_base == "https://llm.example.test/v1"
        assert config.api_key == "env-key"
        assert config.model_name == "env-model"

    def test_load_project_environment_reads_env_file_without_overriding_env(self, tmp_path, monkeypatch):
        env_file = tmp_path / ".env"
        env_file.write_text(
            "\n".join(
                [
                    "ENU_LLM_API_BASE=https://file.example.test/v1",
                    "ENU_LLM_API_KEY=file-key",
                    "ENU_LLM_MODEL=file-model",
                ]
            ),
            encoding="utf-8",
        )

        monkeypatch.delenv("ENU_LLM_API_BASE", raising=False)
        monkeypatch.delenv("ENU_LLM_MODEL", raising=False)
        monkeypatch.setenv("ENU_LLM_API_KEY", "env-key")

        loaded = load_project_environment(env_file)
        config = OpenAILikeConfig()

        try:
            assert loaded is True
            assert config.api_base == "https://file.example.test/v1"
            assert config.api_key == "env-key"
            assert config.model_name == "file-model"
        finally:
            self._clear_llm_env()

    def test_workflow_and_extraction_configs_share_the_same_defaults(self, monkeypatch):
        monkeypatch.setenv("ENU_LLM_API_BASE", "https://shared.example.test/v1")
        monkeypatch.setenv("ENU_LLM_API_KEY", "shared-key")
        monkeypatch.setenv("ENU_LLM_MODEL", "shared-model")

        workflow_config = WorkflowConfig()
        extraction_config = ExtractionConfig()

        assert workflow_config.openailike_api_base == "https://shared.example.test/v1"
        assert workflow_config.openailike_api_key == "shared-key"
        assert workflow_config.openailike_model_name == "shared-model"
        assert extraction_config.api_base == "https://shared.example.test/v1"
        assert extraction_config.api_key == "shared-key"
        assert extraction_config.model_name == "shared-model"

    def test_workflow_to_extraction_config_keeps_openailike_values(self, monkeypatch):
        monkeypatch.setenv("ENU_LLM_API_BASE", "https://workflow.example.test/v1")
        monkeypatch.setenv("ENU_LLM_API_KEY", "workflow-key")
        monkeypatch.setenv("ENU_LLM_MODEL", "workflow-model")

        workflow_config = WorkflowConfig(min_mapping_size=3)
        extraction_config = workflow_config.to_extraction_config()

        assert extraction_config.api_base == "https://workflow.example.test/v1"
        assert extraction_config.api_key == "workflow-key"
        assert extraction_config.model_name == "workflow-model"
        assert extraction_config.min_mapping_size == 3

    def test_document_workflow_uses_shared_openailike_config(self, monkeypatch, tmp_path):
        monkeypatch.setenv("ENU_LLM_API_BASE", "https://workflow.example.test/v1")
        monkeypatch.setenv("ENU_LLM_API_KEY", "workflow-key")
        monkeypatch.setenv("ENU_LLM_MODEL", "workflow-model")

        workflow_config = WorkflowConfig(
            artifacts_dir=str(tmp_path / "artifacts"),
            output_path=str(tmp_path / "enum_results.json"),
            save_artifacts=False,
            min_mapping_size=4,
        )
        workflow = DocumentWorkflow(config=workflow_config)

        assert workflow.extractor.config.api_base == "https://workflow.example.test/v1"
        assert workflow.extractor.config.api_key == "workflow-key"
        assert workflow.extractor.config.model_name == "workflow-model"
        assert workflow.validator.min_mapping_size == 4
        assert workflow.writer.output_path == str(tmp_path / "enum_results.json")

    def test_workflow_config_still_uses_loaded_dotenv_values(self, monkeypatch, tmp_path):
        dotenv_file = tmp_path / ".env"
        dotenv_file.write_text(
            "\n".join(
                [
                    "ENU_LLM_API_BASE=https://workflow-dotenv.example.test/v1",
                    "ENU_LLM_API_KEY=workflow-dotenv-key",
                    "ENU_LLM_MODEL=workflow-dotenv-model",
                ]
            ),
            encoding="utf-8",
        )
        monkeypatch.delenv("ENU_LLM_API_BASE", raising=False)
        monkeypatch.delenv("ENU_LLM_API_KEY", raising=False)
        monkeypatch.delenv("ENU_LLM_MODEL", raising=False)

        load_project_environment(dotenv_path=dotenv_file)
        try:
            workflow_config = WorkflowConfig()
            workflow = DocumentWorkflow(config=workflow_config)

            assert workflow_config.openailike_api_base == "https://workflow-dotenv.example.test/v1"
            assert workflow_config.openailike_api_key == "workflow-dotenv-key"
            assert workflow_config.openailike_model_name == "workflow-dotenv-model"
            assert workflow.extractor.config.api_base == "https://workflow-dotenv.example.test/v1"
            assert workflow.extractor.config.api_key == "workflow-dotenv-key"
            assert workflow.extractor.config.model_name == "workflow-dotenv-model"
        finally:
            self._clear_llm_env()
