"""OpenAI-compatible LLM routing helpers.

The project keeps provider URLs and model names in Python, while allowing
API keys to come from environment variables or a local `.env` file.
"""

import os
import time
from dataclasses import dataclass
from typing import Any, Callable, Optional, Sequence

from llama_index.llms.openai_like import OpenAILike


@dataclass(frozen=True, slots=True)
class OpenAILikeEndpoint:
    """A prioritized OpenAI-compatible endpoint definition."""

    name: str
    api_base: str
    model_name: str
    api_key_env_var: str = "ENU_LLM_API_KEY"
    priority: int = 0
    timeout: float = 60.0
    max_retries: int = 3
    enabled: bool = True


DEFAULT_OPENAILIKE_ENDPOINTS: tuple[OpenAILikeEndpoint, ...] = (
    OpenAILikeEndpoint(
        name="nvidia_deepseek_v32",
        api_base="https://integrate.api.nvidia.com/v1",
        model_name="deepseek-ai/deepseek-v3.2",
        api_key_env_var="ENU_LLM_API_KEY_NVIDIA",
        priority=100,
        timeout=60.0,
        max_retries=3,
    ),
    OpenAILikeEndpoint(
        name="gemini",
        api_base="https://generativelanguage.googleapis.com/v1beta/openai/",
        model_name="gemini-3.1-flash-lite-preview",
        api_key_env_var="ENU_LLM_API_KEY_GEMINI",
        priority=90,
        timeout=60.0,
        max_retries=3,
    ),
    OpenAILikeEndpoint(
        name="modelscope",
        api_base="https://api-inference.modelscope.cn/v1/",
        model_name="MiniMax/MiniMax-M2.5",
        api_key_env_var="ENU_LLM_API_KEY_modelscope",
        priority=80,
        timeout=60.0,
        max_retries=3,
    ),
    OpenAILikeEndpoint(
        name="SILICONFLOW",
        api_base="https://api.siliconflow.cn/v1",
        model_name="deepseek-ai/DeepSeek-V3.2",
        api_key_env_var="SILICONFLOW_API_KEY",
        priority=70,
        timeout=60.0,
        max_retries=3,
    ),
)


def default_openailike_endpoints() -> tuple[OpenAILikeEndpoint, ...]:
    """Return the built-in endpoint catalog ordered by priority."""
    return DEFAULT_OPENAILIKE_ENDPOINTS


def _response_to_text(response: Any) -> Optional[str]:
    """Normalize different LlamaIndex response shapes to plain text."""
    if isinstance(response, dict):
        if response.get("text") is not None:
            return str(response["text"])
        if response.get("content") is not None:
            return str(response["content"])
        return None

    if response is None:
        return None

    if hasattr(response, "text") and response.text is not None:
        return str(response.text)

    return str(response)


def _resolve_endpoint_key(endpoint: OpenAILikeEndpoint, shared_api_key: str) -> str:
    """Resolve the best API key for a provider endpoint."""
    env_key = os.getenv(endpoint.api_key_env_var, "").strip()
    if env_key:
        return env_key
    return shared_api_key.strip()


class RoutedOpenAILike:
    """Try multiple OpenAILike endpoints in priority order with fallback."""

    def __init__(
        self,
        api_key: str,
        endpoints: Optional[Sequence[OpenAILikeEndpoint]] = None,
        *,
        status_callback: Optional[Callable[[dict[str, Any]], None]] = None,
        is_chat_model: bool = True,
        is_function_calling_model: bool = False,
        context_window: int = 16384,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> None:
        self.api_key = api_key.strip()
        self.endpoints = tuple(
            sorted(
                (
                    endpoint for endpoint in (endpoints or DEFAULT_OPENAILIKE_ENDPOINTS)
                    if endpoint.enabled and endpoint.api_base.strip() and endpoint.model_name.strip()
                ),
                key=lambda endpoint: (-endpoint.priority, endpoint.name),
            )
        )
        self._clients: tuple[tuple[OpenAILikeEndpoint, OpenAILike], ...] = tuple(
            (
                endpoint,
                OpenAILike(
                    api_base=endpoint.api_base,
                    api_key=_resolve_endpoint_key(endpoint, self.api_key),
                    model=endpoint.model_name,
                    timeout=endpoint.timeout,
                    max_retries=endpoint.max_retries,
                    is_chat_model=is_chat_model,
                    is_function_calling_model=is_function_calling_model,
                    context_window=context_window,
                    max_tokens=max_tokens,
                    temperature=temperature,
                ),
            )
            for endpoint in self.endpoints
            if _resolve_endpoint_key(endpoint, self.api_key)
        )
        self.endpoints = tuple(endpoint for endpoint, _client in self._clients)
        self._selected_endpoint: Optional[OpenAILikeEndpoint] = None
        self._health_status: dict[str, bool] = {}
        self._attempt_history: list[dict[str, Any]] = []
        self._status_callback = status_callback

    @property
    def selected_endpoint_name(self) -> Optional[str]:
        """Return the last successful endpoint name, if any."""
        return self._selected_endpoint.name if self._selected_endpoint else None

    @property
    def selected_api_base(self) -> Optional[str]:
        """Return the last successful API base, if any."""
        return self._selected_endpoint.api_base if self._selected_endpoint else None

    @property
    def selected_model_name(self) -> Optional[str]:
        """Return the last successful model name, if any."""
        return self._selected_endpoint.model_name if self._selected_endpoint else None

    @property
    def selected_priority(self) -> Optional[int]:
        """Return the last successful priority, if any."""
        return self._selected_endpoint.priority if self._selected_endpoint else None

    @property
    def selected_timeout(self) -> Optional[float]:
        """Return the last successful timeout, if any."""
        return self._selected_endpoint.timeout if self._selected_endpoint else None

    @property
    def selected_max_retries(self) -> Optional[int]:
        """Return the last successful retry budget, if any."""
        return self._selected_endpoint.max_retries if self._selected_endpoint else None

    @property
    def route_attempt_history(self) -> list[dict[str, Any]]:
        """Return the accumulated route attempts for observability."""
        return list(self._attempt_history)

    def _emit_status(self, payload: dict[str, Any]) -> None:
        """Send a best-effort status update to callers that want live progress."""
        if self._status_callback is None:
            return
        try:
            self._status_callback(payload)
        except Exception:
            return

    def probe_endpoints(self, prompt: str = "Health check") -> list[str]:
        """Probe all endpoints and cache their health status."""
        healthy: list[str] = []
        for endpoint, client in self._clients:
            try:
                response = client.complete(prompt)
                text = _response_to_text(response)
                is_healthy = bool(text and text.strip())
                error_text = None
            except Exception as exc:  # pragma: no cover - probe failures are environment-specific
                is_healthy = False
                error_text = f"{exc.__class__.__name__}: {exc}"
            self._health_status[endpoint.name] = is_healthy
            self._attempt_history.append(
                {
                    "endpoint_name": endpoint.name,
                    "api_base": endpoint.api_base,
                    "model_name": endpoint.model_name,
                    "priority": endpoint.priority,
                    "status": "healthy" if is_healthy else "unhealthy",
                    "error": error_text,
                    "probe": True,
                }
            )
            if is_healthy:
                healthy.append(endpoint.name)
        return healthy

    def is_endpoint_healthy(self, endpoint_name: str) -> Optional[bool]:
        """Return the cached health status for a named endpoint."""
        return self._health_status.get(endpoint_name)

    def _ordered_backends(self) -> list[tuple[OpenAILikeEndpoint, OpenAILike]]:
        """Return backends ordered by cached health and configured priority."""
        indexed = list(self._clients)

        def sort_key(item: tuple[OpenAILikeEndpoint, OpenAILike]) -> tuple[int, int, str]:
            endpoint = item[0]
            status = self._health_status.get(endpoint.name)
            unhealthy_rank = 1 if status is False else 0
            return (unhealthy_rank, -endpoint.priority, endpoint.name)

        return sorted(indexed, key=sort_key)

    def complete(
        self,
        prompt: str,
        validator: Optional[Callable[[str], bool]] = None,
    ) -> Optional[str]:
        """Run the prompt against routes until one succeeds."""
        return self.complete_with_validation(prompt, validator=validator)

    def complete_with_validation(
        self,
        prompt: str,
        validator: Optional[Callable[[str], bool]] = None,
    ) -> Optional[str]:
        """Try each backend in priority order and return the first usable text."""
        last_error: Optional[Exception] = None
        ordered_backends = self._ordered_backends()
        total_backends = len(ordered_backends)

        for attempt_index, (endpoint, client) in enumerate(ordered_backends, start=1):
            started_at = time.perf_counter()
            self._emit_status(
                {
                    "type": "llm_route_attempt_started",
                    "endpoint_name": endpoint.name,
                    "api_base": endpoint.api_base,
                    "model_name": endpoint.model_name,
                    "priority": endpoint.priority,
                    "timeout": endpoint.timeout,
                    "max_retries": endpoint.max_retries,
                    "attempt_index": attempt_index,
                    "attempt_total": total_backends,
                }
            )
            try:
                response = client.complete(prompt)
                text = _response_to_text(response)
                if text is None:
                    last_error = RuntimeError(f"{endpoint.name} returned an empty response")
                    self._health_status[endpoint.name] = False
                    attempt_payload = {
                        "endpoint_name": endpoint.name,
                        "api_base": endpoint.api_base,
                        "model_name": endpoint.model_name,
                        "priority": endpoint.priority,
                        "status": "empty_response",
                        "error": str(last_error),
                        "probe": False,
                        "elapsed_seconds": round(time.perf_counter() - started_at, 3),
                    }
                    self._attempt_history.append(attempt_payload)
                    self._emit_status(
                        {
                            "type": "llm_route_attempt_finished",
                            **attempt_payload,
                        }
                    )
                    continue
                if validator is not None and not validator(text):
                    last_error = RuntimeError(f"{endpoint.name} response did not pass validation")
                    self._health_status[endpoint.name] = False
                    attempt_payload = {
                        "endpoint_name": endpoint.name,
                        "api_base": endpoint.api_base,
                        "model_name": endpoint.model_name,
                        "priority": endpoint.priority,
                        "status": "validation_failed",
                        "error": str(last_error),
                        "probe": False,
                        "elapsed_seconds": round(time.perf_counter() - started_at, 3),
                    }
                    self._attempt_history.append(attempt_payload)
                    self._emit_status(
                        {
                            "type": "llm_route_attempt_finished",
                            **attempt_payload,
                        }
                    )
                    continue

                self._selected_endpoint = endpoint
                self._health_status[endpoint.name] = True
                attempt_payload = {
                    "endpoint_name": endpoint.name,
                    "api_base": endpoint.api_base,
                    "model_name": endpoint.model_name,
                    "priority": endpoint.priority,
                    "status": "success",
                    "error": None,
                    "probe": False,
                    "elapsed_seconds": round(time.perf_counter() - started_at, 3),
                }
                self._attempt_history.append(attempt_payload)
                self._emit_status(
                    {
                        "type": "llm_route_attempt_finished",
                        **attempt_payload,
                    }
                )
                return text
            except Exception as exc:  # pragma: no cover - network/provider failures are environment-specific
                last_error = exc
                self._health_status[endpoint.name] = False
                attempt_payload = {
                    "endpoint_name": endpoint.name,
                    "api_base": endpoint.api_base,
                    "model_name": endpoint.model_name,
                    "priority": endpoint.priority,
                    "status": "exception",
                    "error": f"{exc.__class__.__name__}: {exc}",
                    "probe": False,
                    "elapsed_seconds": round(time.perf_counter() - started_at, 3),
                }
                self._attempt_history.append(attempt_payload)
                self._emit_status(
                    {
                        "type": "llm_route_attempt_finished",
                        **attempt_payload,
                    }
                )
                continue

        if last_error is not None:
            raise RuntimeError(
                "All routed OpenAILike backends failed; see route_attempt_history for details"
            ) from last_error
        return None


def build_routed_openailike(
    api_key: str,
    endpoints: Optional[Sequence[OpenAILikeEndpoint]] = None,
    *,
    status_callback: Optional[Callable[[dict[str, Any]], None]] = None,
    is_chat_model: bool = True,
    is_function_calling_model: bool = False,
    context_window: int = 16384,
    max_tokens: int = 1024,
    temperature: float = 0.0,
) -> Optional[RoutedOpenAILike]:
    """Build a routed OpenAILike client when credentials are available."""
    if not api_key.strip():
        return None

    routed = RoutedOpenAILike(
        api_key=api_key,
        endpoints=endpoints,
        status_callback=status_callback,
        is_chat_model=is_chat_model,
        is_function_calling_model=is_function_calling_model,
        context_window=context_window,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return routed if routed.endpoints else None
