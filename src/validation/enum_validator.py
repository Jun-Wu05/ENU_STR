"""Stage 5 validator for extracted enums."""

import re
from typing import Dict, List, Optional, Tuple

from ..extraction.extraction_models import EnumExtraction
from .validation_models import ValidatedEnum


class EnumValidator:
    """Validate extracted enums and keep only structurally sound results."""

    def __init__(self, min_mapping_size: int = 2):
        """Initialize the validator with a minimal mapping size threshold."""
        self.min_mapping_size = min_mapping_size

    _DOCUMENTARY_FIELD_MARKERS = (
        "api",
        "body",
        "benchmark",
        "date",
        "download",
        "field",
        "fields",
        "method",
        "params",
        "request",
        "response",
        "schema",
        "url",
        "path",
        "version",
        "vuln_publish_date",
        "vuln_modify_date",
        "vuln_affected_versions",
        "字段名",
        "字段说明",
        "类型",
        "说明",
        "示例",
        "最近更新时间",
        "下载链接",
        "标准号",
        "标准名称",
        "发布日期",
        "实施日期",
        "链接",
    )

    def _normalize_mapping(self, mapping: Dict[str, str]) -> Dict[str, str]:
        """Normalize mapping keys and values and drop empty entries."""
        normalized: Dict[str, str] = {}
        for key, value in mapping.items():
            key_text = str(key).strip()
            value_text = str(value).strip()
            if key_text and value_text:
                normalized[key_text] = value_text
        return normalized

    def _looks_documentary_text(self, text: str) -> bool:
        """Detect text that looks like documentation prose rather than enum labels."""
        value = text.strip()
        if not value:
            return True

        lowered = value.lower()
        if len(value) > 24:
            return True
        if re.search(r"\d{4}-\d{2}-\d{2}", value):
            return True
        if re.search(r"\d+\.\d+(\.\d+)?", value):
            return True
        if "http://" in lowered or "https://" in lowered:
            return True
        if any(keyword in lowered or keyword in value for keyword in self._DOCUMENTARY_FIELD_MARKERS):
            return True
        if any(keyword in value for keyword in ("必选", "可选", "文档", "参考", "支持", "包含", "用于", "json", "string", "int", "timestamp")):
            return True
        return False

    def _looks_like_documentary_field(self, field: str, title_hint: Optional[str]) -> bool:
        """Reject fields that look like documentation headings or schema names."""
        field_text = field.strip().lower()
        if not field_text:
            return True

        if any(marker in field_text for marker in self._DOCUMENTARY_FIELD_MARKERS):
            return True

        if title_hint:
            title_text = title_hint.strip().lower()
            if any(marker in title_text for marker in self._DOCUMENTARY_FIELD_MARKERS):
                return True

        return False

    def _looks_like_valid_enum(self, field: str, title_hint: Optional[str], mapping: Dict[str, str]) -> bool:
        """Apply coarse heuristics to suppress obvious documentation false positives."""
        if not mapping:
            return False

        if self._looks_like_documentary_field(field, title_hint):
            return False

        if any(self._looks_documentary_text(value) for value in mapping.values()):
            return False

        short_values = sum(1 for value in mapping.values() if len(value.strip()) <= 12)
        if short_values < max(1, len(mapping) - 1):
            return False

        return True

    def validate_extraction(self, extraction: EnumExtraction) -> Optional[ValidatedEnum]:
        """Validate a single extraction and return a validated enum when valid."""
        mapping = self._normalize_mapping(extraction.mapping)
        if len(mapping) < self.min_mapping_size:
            return None
        if not self._looks_like_valid_enum(extraction.field, extraction.title_hint, mapping):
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
