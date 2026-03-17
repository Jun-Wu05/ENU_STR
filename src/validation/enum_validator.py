"""Stage 5 validator for extracted enums."""

from typing import Dict, List, Optional, Tuple

from ..extraction.extraction_models import EnumExtraction
from .validation_models import ValidatedEnum


class EnumValidator:
    """Validate extracted enums and keep only structurally sound results."""

    def __init__(self, min_mapping_size: int = 2):
        """Initialize the validator with a minimal mapping size threshold."""
        self.min_mapping_size = min_mapping_size

    def _normalize_mapping(self, mapping: Dict[str, str]) -> Dict[str, str]:
        """Normalize mapping keys and values and drop empty entries."""
        normalized: Dict[str, str] = {}
        for key, value in mapping.items():
            key_text = str(key).strip()
            value_text = str(value).strip()
            if key_text and value_text:
                normalized[key_text] = value_text
        return normalized

    def validate_extraction(self, extraction: EnumExtraction) -> Optional[ValidatedEnum]:
        """Validate a single extraction and return a validated enum when valid."""
        mapping = self._normalize_mapping(extraction.mapping)
        if len(mapping) < self.min_mapping_size:
            return None

        try:
            return ValidatedEnum(
                field=extraction.field.strip(),
                mapping=mapping,
                confidence=extraction.confidence,
                candidate_id=extraction.candidate_id,
                pattern_type=extraction.pattern_type,
                source_text=extraction.source_text,
                title_hint=extraction.title_hint,
                metadata=extraction.metadata,
            )
        except Exception:
            return None

    def _dedupe(self, enums: List[ValidatedEnum]) -> List[ValidatedEnum]:
        """Deduplicate validated enums while keeping the highest-confidence one."""
        deduped: Dict[Tuple[str, Tuple[Tuple[str, str], ...]], ValidatedEnum] = {}

        for item in enums:
            dedupe_key = (
                item.field,
                tuple(sorted(item.mapping.items())),
            )
            existing = deduped.get(dedupe_key)
            if existing is None or item.confidence > existing.confidence:
                deduped[dedupe_key] = item

        return sorted(
            deduped.values(),
            key=lambda enum: (enum.field, enum.candidate_id or ""),
        )

    def validate_collection(self, extractions: List[EnumExtraction]) -> List[ValidatedEnum]:
        """Validate, filter, and deduplicate a collection of extracted enums."""
        validated = []
        for extraction in extractions:
            item = self.validate_extraction(extraction)
            if item is not None:
                validated.append(item)
        return self._dedupe(validated)
