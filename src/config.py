"""Central configuration helpers for the LlamaIndex-based pipeline."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


ENV_LLM_API_BASE = "ENU_LLM_API_BASE"
ENV_LLM_API_KEY = "ENU_LLM_API_KEY"
ENV_LLM_MODEL = "ENU_LLM_MODEL"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ENV_FILE = PROJECT_ROOT / ".env"
DEFAULT_ARTIFACTS_DIR = "artifacts/latest"
DEFAULT_ENUM_RESULTS_PATH = f"{DEFAULT_ARTIFACTS_DIR}/enum_results.json"


def load_project_environment(dotenv_path: Optional[Path] = None) -> bool:
    """Load the project .env file without overriding explicit environment values."""
    path = dotenv_path or PROJECT_ENV_FILE
    if not path.exists():
        return False
    return load_dotenv(dotenv_path=path, override=False)


def default_openailike_api_base() -> str:
    """Return the default OpenAILike API base."""
    return os.getenv(ENV_LLM_API_BASE, "")


def default_openailike_api_key() -> str:
    """Return the default OpenAILike API key."""
    return os.getenv(ENV_LLM_API_KEY, "")


def default_openailike_model_name() -> str:
    """Return the default OpenAILike model name."""
    return os.getenv(ENV_LLM_MODEL, "openai-like-model")


def default_artifacts_dir() -> str:
    """Return the default directory for workflow artifacts."""
    return DEFAULT_ARTIFACTS_DIR


def default_enum_results_path() -> str:
    """Return the default JSON output path for validated enums."""
    return DEFAULT_ENUM_RESULTS_PATH


@dataclass(frozen=True, slots=True)
class OpenAILikeConfig:
    """Configuration for OpenAI-compatible LLM backends."""

    api_base: str = field(default_factory=default_openailike_api_base)
    api_key: str = field(default_factory=default_openailike_api_key)
    model_name: str = field(default_factory=default_openailike_model_name)
    is_chat_model: bool = True
    is_function_calling_model: bool = False
    context_window: int = 16384
    max_tokens: int = 1024
    temperature: float = 0.0
    use_llamaindex_openai_like: bool = True


def load_openailike_config() -> OpenAILikeConfig:
    """Load OpenAILike settings from environment-backed defaults."""
    return OpenAILikeConfig()
