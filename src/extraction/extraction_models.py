"""Data models for Stage 4 enum extraction."""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from ..config import (
    default_openailike_api_base,
    default_openailike_api_key,
    default_openailike_model_name,
)
from ..llm_client import OpenAILikeEndpoint, default_openailike_endpoints


@dataclass
class EnumExtraction:
    """Structured extraction result produced from an enum candidate."""

    candidate_id: str
    field: str
    mapping: Dict[str, str]
    pattern_type: str
    source_text: str
    title_hint: Optional[str] = None
    confidence: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionConfig:
    """Minimal runtime configuration for enum extraction.

    Environment-backed defaults keep the extractor generic while allowing
    deployments to point at any OpenAI-compatible endpoint.
    """

    api_base: str = field(default_factory=default_openailike_api_base)
    api_key: str = field(default_factory=default_openailike_api_key)
    model_name: str = field(default_factory=default_openailike_model_name)
    llm_routes: tuple[OpenAILikeEndpoint, ...] = field(default_factory=default_openailike_endpoints)
    is_chat_model: bool = True
    is_function_calling_model: bool = False
    context_window: int = 16384
    max_tokens: int = 1024
    temperature: float = 0.0
    use_llamaindex_openai_like: bool = True
    min_mapping_size: int = 2
    prompt_version: str = "stage4_v1"
