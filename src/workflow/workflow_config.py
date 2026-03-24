"""Configuration for the LlamaIndex-based document workflow."""

from dataclasses import dataclass, field

from ..config import (
    default_artifacts_dir,
    default_openailike_api_base,
    default_openailike_api_key,
    default_openailike_model_name,
    default_enum_results_path,
)
from ..extraction.extraction_models import ExtractionConfig
from ..llm_client import OpenAILikeEndpoint, default_openailike_endpoints


@dataclass
class WorkflowConfig:
    """Runtime configuration for the document workflow."""

    artifacts_dir: str = field(default_factory=default_artifacts_dir)
    output_path: str = field(default_factory=default_enum_results_path)
    enable_extraction: bool = True
    save_artifacts: bool = False
    workflow_timeout: float = 120.0

    openailike_api_base: str = field(default_factory=default_openailike_api_base)
    openailike_api_key: str = field(default_factory=default_openailike_api_key)
    openailike_model_name: str = field(default_factory=default_openailike_model_name)
    openailike_routes: tuple[OpenAILikeEndpoint, ...] = field(default_factory=default_openailike_endpoints)
    openailike_is_chat_model: bool = True
    openailike_is_function_calling_model: bool = False
    openailike_context_window: int = 16384
    openailike_max_tokens: int = 1024
    openailike_temperature: float = 0.0
    use_llamaindex_openai_like: bool = True
    min_mapping_size: int = 2

    def to_extraction_config(self) -> ExtractionConfig:
        """Build an ExtractionConfig for the Stage 4 extractor."""
        return ExtractionConfig(
            api_base=self.openailike_api_base,
            api_key=self.openailike_api_key,
            model_name=self.openailike_model_name,
            llm_routes=self.openailike_routes,
            is_chat_model=self.openailike_is_chat_model,
            is_function_calling_model=self.openailike_is_function_calling_model,
            context_window=self.openailike_context_window,
            max_tokens=self.openailike_max_tokens,
            temperature=self.openailike_temperature,
            use_llamaindex_openai_like=self.use_llamaindex_openai_like,
            min_mapping_size=self.min_mapping_size,
        )
