"""LLM-oriented enum extraction skeleton with injectable client support."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from llama_index.llms.openai_like import OpenAILike
from ..detection.enum_models import EnumCandidate
from .extraction_models import EnumExtraction, ExtractionConfig


class EnumExtractor:
    """Build prompts and extract structured enums from Stage 3 candidates."""

    def __init__(self, client=None, llm=None, config: Optional[ExtractionConfig] = None):
        """Initialize the extractor with an optional client or LlamaIndex LLM."""
        self.client = client
        self.config = config or ExtractionConfig()
        if client is not None:
            self.llm = llm
        elif llm is not None:
            self.llm = llm
        else:
            self.llm = self._create_default_llm()

    def _create_default_llm(self) -> Optional[OpenAILike]:
        """Create a default OpenAILike LLM when config and environment allow it."""
        if not self.config.use_llamaindex_openai_like:
            return None
        if not self.config.api_base or not self.config.api_key or not self.config.model_name:
            return None

        return OpenAILike(
            api_base=self.config.api_base,
            api_key=self.config.api_key,
            model=self.config.model_name,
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

        if self.client is not None and callable(self.client):
            response = self.client(prompt)
        elif self.client is not None and hasattr(self.client, "generate") and callable(self.client.generate):
            response = self.client.generate(prompt)
        elif self.llm is not None:
            response = self.llm.complete(prompt)
        else:
            raise TypeError(
                "client must be callable or provide generate(prompt), or a valid LlamaIndex llm must be available"
            )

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
        if parsed_field and parsed_field.strip():
            return parsed_field.strip()
        if candidate.title_hint and candidate.title_hint.strip():
            return candidate.title_hint.strip()
        if candidate.parent_id and candidate.parent_id.strip():
            return candidate.parent_id.strip()
        return "unknown_field"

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
        return {
            "extractor_model": self.config.model_name,
            "prompt_version": self.config.prompt_version,
            "llm_backend": (
                "openai_like"
                if self.llm is not None and self.client is None
                else "custom_client"
                if self.client is not None
                else "none"
            ),
            "candidate_metadata": candidate.metadata,
            "page_number": candidate.page_number,
            "file_path": candidate.file_path,
            "file_type": candidate.file_type,
            "parent_id": candidate.parent_id,
            "raw_response": raw_response,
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
        if self.client is None and self.llm is None:
            return None

        prompt = self.build_prompt(candidate)
        raw_response = self._invoke_client(prompt)
        if not raw_response:
            return None

        payload = self._parse_response_payload(raw_response)
        if payload is None:
            return None

        mapping = self._validate_mapping(payload.get("mapping"))
        if mapping is None:
            return None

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
            metadata=self._build_extraction_metadata(candidate, raw_response),
        )

    def extract_collection(self, candidates: List[EnumCandidate]) -> List[EnumExtraction]:
        """Extract all candidates, keep non-empty results, and return stable order."""
        results: List[EnumExtraction] = []

        for candidate in candidates:
            extraction = self.extract_candidate(candidate)
            if extraction is not None:
                results.append(extraction)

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
