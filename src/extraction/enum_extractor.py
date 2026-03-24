"""LLM-oriented enum extraction skeleton with injectable client support."""

import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from ..detection.enum_models import EnumCandidate
from ..llm_client import build_routed_openailike
from .extraction_models import EnumExtraction, ExtractionConfig


class EnumExtractor:
    """Build prompts and extract structured enums from Stage 3 candidates."""

    _STRUCTURED_FALLBACK_PATTERNS = {
        "numeric_enum",
        "schema_row_enum",
        "table_enum",
        "short_list_enum",
        "keyvalue_enum",
    }

    def __init__(
        self,
        client=None,
        llm=None,
        config: Optional[ExtractionConfig] = None,
        progress_callback: Optional[Callable[[dict[str, Any]], None]] = None,
    ):
        """Initialize the extractor with an optional client or LlamaIndex LLM."""
        self.client = client
        self.config = config or ExtractionConfig()
        self.progress_callback = progress_callback
        if client is not None:
            self.llm = llm
        elif llm is not None:
            self.llm = llm
        else:
            self.llm = self._create_default_llm()

    def _emit_progress(self, payload: Dict[str, Any]) -> None:
        """Emit a best-effort progress payload for UI or CLI consumers."""
        if self.progress_callback is None:
            return
        try:
            self.progress_callback(payload)
        except Exception:
            return

    def _create_default_llm(self) -> Optional[object]:
        """Create a routed OpenAILike LLM when config and environment allow it."""
        if not self.config.use_llamaindex_openai_like:
            return None
        if not self.config.api_key:
            return None

        return build_routed_openailike(
            api_key=self.config.api_key,
            endpoints=self.config.llm_routes,
            status_callback=self._emit_progress,
            is_chat_model=self.config.is_chat_model,
            is_function_calling_model=self.config.is_function_calling_model,
            context_window=self.config.context_window,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
        )

    def _build_candidate_context(self, candidate: EnumCandidate) -> Dict[str, Any]:
        """Normalize a candidate into a stable prompt-building context."""
        items = [
            {"key": item.key, "value": item.value}
            for item in candidate.items
        ]
        return {
            "prompt_version": self.config.prompt_version,
            "candidate_id": candidate.candidate_id,
            "pattern_type": candidate.pattern_type,
            "title_hint": candidate.title_hint or "N/A",
            "source_text": candidate.text.strip(),
            "items": items,
            "page_number": candidate.page_number,
            "file_path": candidate.file_path,
            "file_type": candidate.file_type,
            "parent_id": candidate.parent_id,
            "confidence": candidate.confidence,
            "metadata": candidate.metadata,
        }

    def _candidate_supports_fallback(self, candidate: EnumCandidate) -> bool:
        """Return True when the detector output is structured enough for a rule fallback."""
        return (
            candidate.pattern_type in self._STRUCTURED_FALLBACK_PATTERNS
            and len(candidate.items) >= self.config.min_mapping_size
        )

    def _mapping_is_identity(self, mapping: Dict[str, str]) -> bool:
        """Return True when every mapping entry is a trivial self-mapping."""
        if not mapping:
            return False
        return all(
            str(key).strip().lower() == str(value).strip().lower()
            for key, value in mapping.items()
        )

    def _build_fallback_extraction(
        self,
        candidate: EnumCandidate,
        *,
        reason: str = "llm_unavailable_or_failed",
        raw_response: str = "",
    ) -> Optional[EnumExtraction]:
        """Build a deterministic extraction from a structured candidate."""
        if not self._candidate_supports_fallback(candidate):
            return None

        mapping = self._validate_mapping(
            {item.key: item.value for item in candidate.items}
        )
        if mapping is None:
            return None

        field = self._infer_field(candidate, candidate.title_hint)
        return EnumExtraction(
            candidate_id=candidate.candidate_id,
            field=field,
            mapping=mapping,
            pattern_type=candidate.pattern_type,
            source_text=candidate.text,
            title_hint=candidate.title_hint,
            confidence=min(0.85, max(0.55, candidate.confidence - 0.05)),
            metadata={
                **candidate.metadata,
                "extractor_model": "rule_fallback",
                "llm_backend": "rule_fallback",
                "raw_response": raw_response,
                "fallback_reason": reason,
                "extraction_mode": "rule_fallback",
            },
        )

    def build_prompt(self, candidate: EnumCandidate) -> str:
        """Build a stable extraction prompt from normalized candidate context."""
        context = self._build_candidate_context(candidate)
        items_text = "\n".join(
            f"- {item['key']}: {item['value']}"
            for item in context["items"]
        )
        return (
            "Extract a structured enum field from the candidate below.\n\n"
            f"Prompt Version: {context['prompt_version']}\n"
            f"Pattern Type: {context['pattern_type']}\n"
            f"Title Hint: {context['title_hint']}\n"
            f"Candidate ID: {context['candidate_id']}\n"
            f"Candidate Confidence: {context['confidence']}\n"
            f"Page Number: {context['page_number']}\n"
            f"File Path: {context['file_path'] or 'N/A'}\n"
            f"Parent ID: {context['parent_id'] or 'N/A'}\n"
            "Detected Items:\n"
            f"{items_text}\n\n"
            "Source Text:\n"
            f"{context['source_text']}\n\n"
            "Return a JSON object with this shape:\n"
            '{\n'
            '  "field": "string",\n'
            '  "mapping": {\n'
            '    "key": "value"\n'
            "  }\n"
            "}\n"
        )

    def _invoke_client(self, prompt: str) -> Optional[str]:
        """Call the injected client or LlamaIndex LLM using the minimal protocol."""
        if self.client is None and self.llm is None:
            return None

        try:
            if self.client is not None and callable(self.client):
                response = self.client(prompt)
            elif self.client is not None and hasattr(self.client, "generate") and callable(self.client.generate):
                response = self.client.generate(prompt)
            elif self.llm is not None and hasattr(self.llm, "complete_with_validation"):
                response = self.llm.complete_with_validation(
                    prompt,
                    validator=self._is_parseable_response,
                )
            elif self.llm is not None:
                response = self.llm.complete(prompt)
            else:
                raise TypeError(
                    "client must be callable or provide generate(prompt), or a valid LlamaIndex llm must be available"
                )
        except Exception:
            return None

        if isinstance(response, dict):
            if "text" in response and response["text"] is not None:
                return str(response["text"])
            if "content" in response and response["content"] is not None:
                return str(response["content"])
            return None

        if response is None:
            return None

        if hasattr(response, "text") and response.text is not None:
            return str(response.text)

        return str(response)

    def _is_parseable_response(self, raw_text: str) -> bool:
        """Validate whether a provider response can be parsed into enum JSON."""
        payload = self._parse_response_payload(raw_text)
        if payload is None:
            return False
        return self._validate_mapping(payload.get("mapping")) is not None

    def _extract_json_text(self, raw_text: str) -> Optional[str]:
        """Extract JSON text from a raw client response.

        Supports plain JSON strings and fenced code blocks such as
        ```json ... ```.
        """
        text = raw_text.strip()
        if not text:
            return None

        fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fenced_match:
            return fenced_match.group(1).strip()

        if text.startswith("{") and text.endswith("}"):
            return text

        brace_match = re.search(r"(\{.*\})", text, re.DOTALL)
        if brace_match:
            return brace_match.group(1).strip()

        return None

    def _parse_response_payload(self, raw_text: str) -> Optional[Dict[str, Any]]:
        """Parse a raw client response into a dictionary payload."""
        json_text = self._extract_json_text(raw_text)
        if not json_text:
            return None

        try:
            payload = json.loads(json_text)
        except json.JSONDecodeError:
            return None

        return payload if isinstance(payload, dict) else None

    def _infer_field(
        self,
        candidate: EnumCandidate,
        parsed_field: Optional[str],
    ) -> str:
        """Infer a field name using the agreed minimal fallback order."""
        if candidate.title_hint and candidate.title_hint.strip():
            return candidate.title_hint.strip()
        if parsed_field and parsed_field.strip():
            return parsed_field.strip()
        if candidate.parent_id and candidate.parent_id.strip():
            return candidate.parent_id.strip()
        return "unknown_field"

    def _mapping_looks_like_position_labels(
        self,
        mapping: Dict[str, str],
        candidate: EnumCandidate,
    ) -> bool:
        """Detect LLM outputs that replaced identity table values with synthetic 1..N keys."""
        candidate_keys = [str(item.key).strip() for item in candidate.items if str(item.key).strip()]
        mapping_keys = [str(key).strip() for key in mapping.keys() if str(key).strip()]
        if not candidate_keys or not mapping_keys or len(candidate_keys) != len(mapping_keys):
            return False

        if not all(key == str(index) for index, key in enumerate(mapping_keys, start=1)):
            return False

        if any(key == str(index) for index, key in enumerate(candidate_keys, start=1)):
            return False

        return True

    def _validate_mapping(self, mapping: Any) -> Optional[Dict[str, str]]:
        """Validate and normalize an extracted mapping dictionary."""
        if not isinstance(mapping, dict):
            return None

        normalized: Dict[str, str] = {}
        for key, value in mapping.items():
            key_text = str(key).strip()
            value_text = str(value).strip()
            if not key_text or not value_text:
                continue
            normalized[key_text] = value_text

        if len(normalized) < self.config.min_mapping_size:
            return None

        return normalized

    def _compute_extraction_confidence(
        self,
        candidate: EnumCandidate,
        mapping: Dict[str, str],
        field_from_response: bool,
    ) -> float:
        """Compute a small, stable extraction confidence in the range 0~1."""
        confidence = candidate.confidence * 0.8
        confidence += min(0.15, 0.03 * len(mapping))
        if field_from_response:
            confidence += 0.05

        return max(0.0, min(1.0, confidence))

    def _build_extraction_metadata(
        self,
        candidate: EnumCandidate,
        raw_response: str,
    ) -> Dict[str, Any]:
        """Build a compact metadata payload for Stage 4 debugging."""
        backend_name = "none"
        backend_model = self.config.model_name
        backend_base = self.config.api_base
        backend_priority = None
        backend_timeout = None
        backend_max_retries = None
        if self.client is not None:
            backend_name = "custom_client"
        elif self.llm is not None:
            backend_name = getattr(self.llm, "selected_endpoint_name", None) or "openai_like"
            backend_model = getattr(self.llm, "selected_model_name", None) or backend_model
            backend_base = getattr(self.llm, "selected_api_base", None) or backend_base
            backend_priority = getattr(self.llm, "selected_priority", None)
            backend_timeout = getattr(self.llm, "selected_timeout", None)
            backend_max_retries = getattr(self.llm, "selected_max_retries", None)
        route_attempt_history = getattr(self.llm, "route_attempt_history", None)
        return {
            "extractor_model": backend_model,
            "extractor_api_base": backend_base,
            "prompt_version": self.config.prompt_version,
            "llm_backend": backend_name,
            "llm_provider_priority": backend_priority,
            "llm_provider_timeout": backend_timeout,
            "llm_provider_max_retries": backend_max_retries,
            "candidate_metadata": candidate.metadata,
            "page_number": candidate.page_number,
            "file_path": candidate.file_path,
            "file_type": candidate.file_type,
            "parent_id": candidate.parent_id,
            "raw_response": raw_response,
            "llm_route_attempt_history": route_attempt_history,
        }

    def _extraction_to_dict(self, extraction: EnumExtraction) -> Dict[str, Any]:
        """Convert an extraction into a JSON-serializable dictionary."""
        return {
            "candidate_id": extraction.candidate_id,
            "field": extraction.field,
            "mapping": extraction.mapping,
            "pattern_type": extraction.pattern_type,
            "source_text": extraction.source_text,
            "title_hint": extraction.title_hint,
            "confidence": extraction.confidence,
            "metadata": extraction.metadata,
        }

    def extract_candidate(self, candidate: EnumCandidate) -> Optional[EnumExtraction]:
        """Extract a single enum candidate when a client is available."""
        raw_response: Optional[str] = None
        if self.client is not None or self.llm is not None:
            prompt = self.build_prompt(candidate)
            raw_response = self._invoke_client(prompt)
            if raw_response:
                payload = self._parse_response_payload(raw_response)
                if payload is not None:
                    mapping = self._validate_mapping(payload.get("mapping"))
                    if mapping is not None:
                        if (
                            candidate.pattern_type == "schema_row_enum"
                            and self._mapping_is_identity(mapping)
                        ):
                            fallback = self._build_fallback_extraction(
                                candidate,
                                reason="llm_mapping_identity_fallback",
                                raw_response=raw_response,
                            )
                            if fallback is not None:
                                return fallback
                        if (
                            candidate.pattern_type == "schema_row_enum"
                            and self._mapping_looks_like_position_labels(mapping, candidate)
                        ):
                            fallback = self._build_fallback_extraction(
                                candidate,
                                reason="llm_mapping_position_fallback",
                                raw_response=raw_response,
                            )
                            if fallback is not None:
                                return fallback
                        parsed_field = payload.get("field")
                        field = self._infer_field(candidate, parsed_field)
                        confidence = self._compute_extraction_confidence(
                            candidate=candidate,
                            mapping=mapping,
                            field_from_response=bool(parsed_field and str(parsed_field).strip()),
                        )
                        return EnumExtraction(
                            candidate_id=candidate.candidate_id,
                            field=field,
                            mapping=mapping,
                            pattern_type=candidate.pattern_type,
                            source_text=candidate.text,
                            title_hint=candidate.title_hint,
                            confidence=confidence,
                            metadata={
                                **self._build_extraction_metadata(candidate, raw_response),
                                "extraction_mode": "llm",
                            },
                        )

        fallback = self._build_fallback_extraction(
            candidate,
            reason="llm_unavailable_or_failed",
            raw_response=raw_response or "",
        )
        if fallback is not None:
            return fallback

        return None

    def extract_collection(self, candidates: List[EnumCandidate]) -> List[EnumExtraction]:
        """Extract all candidates, keep non-empty results, and return stable order."""
        results: List[EnumExtraction] = []
        total_candidates = len(candidates)

        for index, candidate in enumerate(candidates, start=1):
            self._emit_progress(
                {
                    "type": "extraction_candidate_started",
                    "candidate_id": candidate.candidate_id,
                    "title_hint": candidate.title_hint,
                    "pattern_type": candidate.pattern_type,
                    "candidate_index": index,
                    "candidate_total": total_candidates,
                }
            )
            extraction = self.extract_candidate(candidate)
            if extraction is not None:
                results.append(extraction)
            self._emit_progress(
                {
                    "type": "extraction_candidate_finished",
                    "candidate_id": candidate.candidate_id,
                    "title_hint": candidate.title_hint,
                    "pattern_type": candidate.pattern_type,
                    "candidate_index": index,
                    "candidate_total": total_candidates,
                    "status": "extracted" if extraction is not None else "skipped",
                }
            )

        return sorted(
            results,
            key=lambda extraction: (
                extraction.field,
                extraction.pattern_type,
                extraction.candidate_id,
            ),
        )

    def save_extractions(self, extractions: List[EnumExtraction], path: str) -> None:
        """Save extraction results to a JSON file for Stage 4 debugging."""
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [self._extraction_to_dict(extraction) for extraction in extractions]
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
