"""Stage 5 validator for extracted enums."""

import re
import unicodedata
from typing import Dict, List, Optional, Tuple

from ..extraction.extraction_models import EnumExtraction
from .validation_models import ValidatedEnum


class EnumValidator:
    """Validate extracted enums and keep only structurally sound results."""

    _GENERIC_OUTPUT_FIELDS = {
        "state",
        "status",
        "level",
        "type",
        "format",
        "mode",
        "状态",
        "等级",
        "类型",
        "格式",
        "方式",
        "模式",
        "级别",
    }

    _LOW_VALUE_OUTPUT_FIELDS = {
        "file_type",
        "filetype",
        "mime_type",
        "content_type",
        "复现方式",
    }

    _FIELD_ALIASES = {
        "事件状态": "event_state",
        "事件等级": "event_level",
        "风险等级": "risk_level",
        "严重等级": "risk_level",
        "数据格式": "data_format",
        "数据类型": "data_type",
        "状态": "state",
        "等级": "level",
        "格式": "format",
        "类型": "type",
        "方式": "mode",
        "模式": "mode",
        "级别": "level",
        "severity_level": "risk_level",
        "event_state": "event_state",
        "event_level": "event_level",
        "risk_level": "risk_level",
        "data_format": "data_format",
        "data_type": "data_type",
    }

    _PATTERN_PRIORITY = {
        "schema_row_enum": 3,
        "table_enum": 2,
        "numeric_enum": 1,
        "keyvalue_enum": 1,
        "short_list_enum": 0,
    }

    def __init__(self, min_mapping_size: int = 2):
        """Initialize the validator with a minimal mapping size threshold."""
        self.min_mapping_size = min_mapping_size

    _DOCUMENTARY_FIELD_MARKERS = (
        "api",
        "body",
        "benchmark",
        "date",
        "download",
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

    def _raw_field_key(self, field: str) -> str:
        """Build a stable key for exact-field deduplication without semantic folding."""
        return unicodedata.normalize("NFKC", field or "").strip()

    def _normalize_field_name(self, field: str, title_hint: Optional[str] = None) -> str:
        """Normalize a field name into a stable canonical form."""
        field_text = unicodedata.normalize("NFKC", field or "").strip()
        title_text = unicodedata.normalize("NFKC", title_hint or "").strip()
        if not field_text and title_text:
            field_text = title_text

        if not field_text:
            return "unknown_field"

        lowered_source = field_text.lower()
        if field_text in self._FIELD_ALIASES:
            return self._FIELD_ALIASES[field_text]
        if lowered_source in self._FIELD_ALIASES:
            return self._FIELD_ALIASES[lowered_source]

        semantic_title = title_text.lower()
        if semantic_title:
            if "事件状态" in title_text:
                return "event_state"
            if "事件等级" in title_text:
                return "event_level"
            if "数据格式" in title_text:
                return "data_format"
            if "数据类型" in title_text:
                return "data_type"
            if "风险等级" in title_text or "严重等级" in title_text or "severity" in semantic_title:
                return "risk_level"

        for alias_text, canonical in sorted(self._FIELD_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
            if alias_text and alias_text in field_text:
                return canonical

        if re.search(r"[A-Za-z]", field_text):
            canonical = re.sub(r"(?<!^)(?=[A-Z])", "_", field_text)
            canonical = re.sub(r"[\s\-/\\：:，,。]+", "_", canonical)
            canonical = re.sub(r"_+", "_", canonical).strip("_")
            canonical = canonical.lower()
            if canonical:
                return canonical

        return field_text

    def _normalize_mapping_value(self, value: str) -> str:
        """Normalize a mapping value for semantic deduplication."""
        normalized = unicodedata.normalize("NFKC", value or "").strip()
        if normalized.isascii():
            normalized = normalized.lower()
        return normalized

    def _mapping_signature(self, mapping: Dict[str, str]) -> Tuple[Tuple[str, str], ...]:
        """Build a stable normalized mapping signature for semantic comparison."""
        return tuple(
            sorted(
                (
                    self._normalize_mapping_value(str(key)),
                    self._normalize_mapping_value(str(value)),
                )
                for key, value in mapping.items()
            )
        )

    def _mapping_is_identity(self, mapping: Dict[str, str]) -> bool:
        """Return True when each key simply mirrors its value."""
        if not mapping:
            return False
        return all(
            self._normalize_mapping_value(str(key)) == self._normalize_mapping_value(str(value))
            for key, value in mapping.items()
        )

    def _looks_like_noise_identity_mapping(self, mapping: Dict[str, str]) -> bool:
        """Reject identity mappings that are actually descriptive platform lists."""
        if not self._mapping_is_identity(mapping):
            return False

        values = [str(value).strip() for value in mapping.values() if str(value).strip()]
        if len(values) < self.min_mapping_size:
            return False

        explanation_markers = (
            "主要分为",
            "细分资产",
            "之前的是英文",
            "对应如下",
        )
        has_explanation = any(
            marker in value
            for value in values
            for marker in explanation_markers
        )
        has_platform_path = any("\\" in value or "/" in value for value in values)
        return has_explanation and has_platform_path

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

    def _looks_like_status_code_table(self, field: str, title_hint: Optional[str], mapping: Dict[str, str]) -> bool:
        """Allow long status-code descriptions that are valid table mappings."""
        normalized_field = self._normalize_field_name(field, title_hint)
        title_text = unicodedata.normalize("NFKC", title_hint or "").strip().lower()
        if normalized_field not in {"返回码", "status_code", "statuscode", "return_code", "returncode"}:
            if "返回码" not in title_text and "状态码含义" not in title_text:
                return False

        if len(mapping) < self.min_mapping_size:
            return False

        return all(re.fullmatch(r"\d{3,4}", str(key).strip()) for key in mapping.keys())

    def _looks_like_documentary_field(self, field: str, title_hint: Optional[str]) -> bool:
        """Reject fields that look like documentation headings or schema names."""
        field_text = unicodedata.normalize("NFKC", field or "").strip().lower()
        title_text = unicodedata.normalize("NFKC", title_hint or "").strip().lower()
        if not field_text:
            return True

        exact_markers = {
            "api",
            "body",
            "benchmark",
            "date",
            "download",
            "field",
            "fields",
            "schema",
            "version",
            "url",
            "path",
            "request",
            "response",
            "description",
            "说明",
            "字段",
            "字段名",
            "字段说明",
            "示例",
        }
        if field_text in exact_markers:
            return True
        if title_text in exact_markers:
            return True

        if field_text.startswith(("api_", "schema_", "doc_", "field_")):
            return True

        return False

    def _is_overly_generic_output_field(self, field: str) -> bool:
        """Reject bare generic output field names that are too ambiguous to keep."""
        field_text = unicodedata.normalize("NFKC", field or "").strip()
        if not field_text:
            return True

        return field_text in self._GENERIC_OUTPUT_FIELDS or field_text.lower() in self._GENERIC_OUTPUT_FIELDS

    def _is_low_value_output_field(self, field: str, title_hint: Optional[str]) -> bool:
        """Reject fields that are syntactically enum-like but not useful business enums."""
        field_text = unicodedata.normalize("NFKC", field or "").strip()
        title_text = unicodedata.normalize("NFKC", title_hint or "").strip()
        lowered_field = field_text.lower()
        lowered_title = title_text.lower()

        if lowered_field in self._LOW_VALUE_OUTPUT_FIELDS:
            return True
        if field_text in self._LOW_VALUE_OUTPUT_FIELDS or title_text in self._LOW_VALUE_OUTPUT_FIELDS:
            return True
        if field_text and field_text[0].isdigit():
            return True
        if lowered_field.endswith("distinfo") or lowered_title.endswith("distinfo"):
            return True

        return False

    def _looks_like_valid_enum(self, field: str, title_hint: Optional[str], mapping: Dict[str, str]) -> bool:
        """Apply coarse heuristics to suppress obvious documentation false positives."""
        if not mapping:
            return False

        normalized_field = self._normalize_field_name(field, title_hint)
        if self._looks_like_status_code_table(normalized_field, title_hint, mapping):
            return True
        if self._looks_like_documentary_field(normalized_field, title_hint):
            return False
        if self._looks_like_noise_identity_mapping(mapping):
            return False

        if any(self._looks_documentary_text(value) for value in mapping.values()):
            return False

        short_values = sum(1 for value in mapping.values() if len(value.strip()) <= 12)
        if short_values < max(1, len(mapping) - 1):
            return False

        return True

    def validate_extraction(self, extraction: EnumExtraction) -> Optional[ValidatedEnum]:
        """Validate a single extraction and return a validated enum when valid."""
        raw_field = self._raw_field_key(extraction.field)
        if not raw_field:
            return None
        if self._is_overly_generic_output_field(raw_field):
            return None
        if self._is_low_value_output_field(raw_field, extraction.title_hint):
            return None

        mapping = self._normalize_mapping(extraction.mapping)
        if len(mapping) < self.min_mapping_size:
            return None
        if not self._looks_like_valid_enum(raw_field, extraction.title_hint, mapping):
            return None

        canonical_field = self._normalize_field_name(raw_field, extraction.title_hint)
        normalized_mapping = {
            key: self._normalize_mapping_value(value)
            for key, value in mapping.items()
        }

        try:
            return ValidatedEnum(
                field=raw_field,
                mapping=mapping,
                confidence=extraction.confidence,
                candidate_id=extraction.candidate_id,
                pattern_type=extraction.pattern_type,
                source_text=extraction.source_text,
                title_hint=extraction.title_hint,
                metadata={
                    **extraction.metadata,
                    "canonical_field": canonical_field,
                    "normalized_mapping_values": normalized_mapping,
                    "source_field": raw_field,
                },
            )
        except Exception:
            return None

    def _dedupe(self, enums: List[ValidatedEnum]) -> List[ValidatedEnum]:
        """Deduplicate validated enums by exact raw field name only."""
        deduped: Dict[str, ValidatedEnum] = {}

        for item in enums:
            raw_field = self._raw_field_key(item.field)
            existing = deduped.get(raw_field)
            if existing is None:
                deduped[raw_field] = item
                continue

            existing_priority = self._PATTERN_PRIORITY.get(existing.pattern_type, -1)
            item_priority = self._PATTERN_PRIORITY.get(item.pattern_type, -1)
            existing_signature = self._mapping_signature(existing.mapping)
            item_signature = self._mapping_signature(item.mapping)
            should_replace = False
            if item_signature == existing_signature and item.confidence > existing.confidence:
                should_replace = True
            elif item.confidence > existing.confidence:
                should_replace = True
            elif item.confidence == existing.confidence:
                if item_priority > existing_priority:
                    should_replace = True
                elif item_priority == existing_priority:
                    if len(item.mapping) > len(existing.mapping):
                        should_replace = True
                    elif len(item.mapping) == len(existing.mapping):
                        should_replace = item.candidate_id < existing.candidate_id

            if should_replace:
                deduped[raw_field] = item

        return sorted(
            deduped.values(),
            key=lambda enum: (enum.field, enum.candidate_id or ""),
        )

    def dedupe_validated(self, enums: List[ValidatedEnum]) -> List[ValidatedEnum]:
        """Public helper for re-deduplicating validated enums at workflow boundaries."""
        return self._dedupe(enums)

    def validate_collection(self, extractions: List[EnumExtraction]) -> List[ValidatedEnum]:
        """Validate, filter, and deduplicate a collection of extracted enums."""
        validated = []
        for extraction in extractions:
            item = self.validate_extraction(extraction)
            if item is not None:
                validated.append(item)
        return self._dedupe(validated)
