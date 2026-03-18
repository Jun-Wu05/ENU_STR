"""Stage 3 enum candidate detector with basic numeric and key-value rules."""

import hashlib
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .enum_models import DetectionConfig, EnumCandidate, EnumItem
from ..ingestion.node_models import NodeCollection, TextNode


class EnumDetector:
    """Detect enum candidates from Stage 2 text nodes."""

    _GENERIC_TITLE_KEYWORDS = {
        "api",
        "body",
        "date",
        "description",
        "doc",
        "document",
        "field",
        "format",
        "method",
        "param",
        "params",
        "request",
        "response",
        "schema",
        "table",
        "version",
        "文档",
        "说明",
        "字段",
        "参数",
        "请求",
        "响应",
        "格式",
        "版本",
        "日期",
        "表",
    }

    def __init__(self, config: Optional[DetectionConfig] = None):
        """Initialize the detector with minimal runtime configuration."""
        self.config = config or DetectionConfig()
        self.numeric_pattern = re.compile(
            r"^\s*(\d+)\s*(?:[：:、]\s*|[\.．]\s+)(.+?)\s*$",
            re.MULTILINE,
        )
        self.numeric_inline_colon_pattern = re.compile(
            r"(\d+)\s*[：:、]\s*([^\n]+?)(?=(?:\s+\d+\s*[：:、])|$)"
        )
        self.numeric_inline_dot_pattern = re.compile(
            r"(\d+)\s*[\.．]\s+(?!\d)([^\n]+?)(?=(?:\s+\d+\s*[：:、\.．])|$)"
        )
        self.keyvalue_pattern = re.compile(
            r"^\s*([A-Za-z0-9_]+)\s*[：:]\s*(.+?)\s*$",
            re.MULTILINE,
        )
        self.table_pattern = re.compile(
            r"^\s*([^|\n]+?)\s*\|\s*([^|\n]+?)\s*$",
            re.MULTILINE,
        )

    def normalize_candidate_text(self, text: str) -> str:
        """Normalize node text while preserving enum delimiters."""
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        normalized = re.sub(
            r"([^\n]+?[：:])(?=\d+\s*[：:、\.．])",
            r"\1\n",
            normalized,
        )
        normalized = re.sub(r"[ \t]+", " ", normalized)
        normalized = re.sub(r"\n\s*\n+", "\n", normalized)
        normalized = re.sub(r"([:：、])\s+", r"\1", normalized)
        return normalized.strip()

    def _is_generic_title_hint(self, title_hint: Optional[str]) -> bool:
        """Return True when the title hint looks like documentation noise."""
        if not title_hint:
            return True

        title = title_hint.strip()
        if not title:
            return True
        if len(title) > self.config.max_title_hint_length:
            return True

        lowered = title.lower()
        hit_count = sum(
            1 for keyword in self._GENERIC_TITLE_KEYWORDS
            if keyword in lowered or keyword in title
        )
        if hit_count >= 2:
            return True

        if len(title) > 12 and (" " in title or "　" in title):
            return True

        return False

    def _item_value_is_enum_like(self, value: str) -> bool:
        """Check whether a detected item value looks like an enum label."""
        value_text = value.strip()
        if not value_text:
            return False

        if len(value_text) > self.config.max_item_value_length:
            return False

        lowered = value_text.lower()
        if re.search(r"\d{4}-\d{2}-\d{2}", value_text):
            return False
        if re.search(r"\d+\.\d+(\.\d+)?", value_text):
            return False
        if value_text[:1].isdigit():
            return False
        if "http://" in lowered or "https://" in lowered:
            return False
        if any(keyword in value_text for keyword in ("必选", "可选", "字段", "参数", "请求", "响应", "说明", "文档", "参考", "支持", "包含", "用于", "数字", "列表", "筛选", "表示", "根据", "每一项", "其中", "选项", "事件状态", "事件等级", "风险等级", "风险级别")):
            return False

        return True

    def _contains_code_like_text(self, text: str) -> bool:
        """Detect ASCII-art, code snippets, and path-like text."""
        lowered = text.lower()
        if "```" in text:
            return True
        if re.search(r"(^|\n)\s*[\|\+\-\*=]{4,}", text):
            return True
        if re.search(r"[\{\}\[\]<>]{3,}", text):
            return True
        if re.search(r"</?[a-z][^>]*>", lowered):
            return True
        if re.search(r"[/\\]{2,}", text):
            return True
        if re.search(r"\b(?:curl|wget|python|openapi|swagger)\b", lowered):
            return True
        return False

    def _contains_documentary_markers(self, text: str, *, strict: bool = False) -> bool:
        """Detect long documentation-like paragraphs that should not become enums."""
        lowered = text.lower()
        markers = (
            "api",
            "jsonrpc",
            "body",
            "method",
            "params",
            "token",
            "最近更新时间",
            "下载链接",
            "benchmark",
            "schema",
            "字段说明",
            "字段名",
            "类型",
            "说明",
            "示例",
            "json示例",
            "代码片段",
            "代码",
            "url",
            "路径",
            "version",
            "版本",
            "日期",
            "标准号",
            "标准名称",
            "发布日期",
            "实施日期",
            "链接",
            "vuln_publish_date",
            "vuln_modify_date",
            "vuln_affected_versions",
        )
        if "http://" in lowered or "https://" in lowered:
            return True
        if self._contains_code_like_text(text):
            return True

        hit_count = sum(1 for marker in markers if marker in lowered or marker in text)
        if strict:
            return hit_count >= 1
        if hit_count >= 2:
            return True
        return False

    def _is_temporal_or_version_value(self, value: str) -> bool:
        """Return True when a value looks like a date, time, or version string."""
        value_text = value.strip()
        if not value_text:
            return False

        lowered = value_text.lower()
        if re.fullmatch(r"\d{1,2}[:：]\d{2}(?:[:：]\d{2})?", value_text):
            return True
        if re.fullmatch(r"\d{4}[-/]\d{2}[-/]\d{2}(?:\s+\d{1,2}[:：]\d{2}(?:[:：]\d{2})?)?", value_text):
            return True
        if re.fullmatch(r"\d+\.\d+(?:\.\d+)?", value_text):
            return True
        if re.fullmatch(r"v?\d+(?:\.\d+){1,4}", lowered):
            return True
        if "http://" in lowered or "https://" in lowered:
            return True
        return False

    def _match_line_ratio(self, text: str, pattern_type: str) -> float:
        """Compute how much of the node text participates in the enum pattern."""
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        if not lines:
            return 0.0

        matched_lines = 0
        for line in lines:
            if pattern_type == "numeric_enum":
                if (
                    self.numeric_inline_colon_pattern.findall(line)
                    or self.numeric_inline_dot_pattern.findall(line)
                    or self.numeric_pattern.match(line)
                ):
                    matched_lines += 1
            elif pattern_type == "keyvalue_enum":
                if self.keyvalue_pattern.match(line):
                    matched_lines += 1
            elif pattern_type == "table_enum":
                if self.table_pattern.match(line):
                    matched_lines += 1
            elif pattern_type == "short_list_enum":
                if len(line) <= self.config.short_list_max_item_length and not re.search(r"[：:|]", line):
                    matched_lines += 1

        return matched_lines / len(lines)

    def _looks_like_enum_section(
        self,
        node: TextNode,
        normalized_text: str,
        items: List[EnumItem],
        pattern_type: str,
    ) -> bool:
        """Apply coarse structural filters before building a candidate."""
        title_hint = self._extract_title_hint(node)
        block_types = set(self._get_block_types(node))
        has_compact_anchor = self._has_compact_enum_anchor(normalized_text, items)
        has_numeric_anchor = self._has_numeric_enum_anchor(normalized_text, items)
        has_schema_anchor = self._has_schema_row_anchor(normalized_text, title_hint, items)

        if pattern_type == "schema_row_enum":
            return has_schema_anchor and all(self._item_value_is_enum_like(item.value) for item in items)

        if pattern_type in {"numeric_enum", "keyvalue_enum", "table_enum"}:
            if self._contains_documentary_markers(normalized_text) and not has_numeric_anchor:
                return False

            has_structural_block = bool(block_types.intersection({"list", "table", "title"}))
            if not has_structural_block and title_hint and self._is_generic_title_hint(title_hint) and not has_numeric_anchor:
                return False

            if not has_numeric_anchor and self._match_line_ratio(normalized_text, pattern_type) < self.config.min_enum_line_ratio:
                return False

        if pattern_type in {"short_list_enum"}:
            if self._contains_documentary_markers(normalized_text, strict=True) and not has_compact_anchor:
                return False
            if not has_compact_anchor and self._match_line_ratio(normalized_text, pattern_type) < self.config.min_enum_line_ratio:
                return False

        if any(not self._item_value_is_enum_like(item.value) for item in items):
            return False

        return True

    def _has_numeric_enum_anchor(self, text: str, items: List[EnumItem]) -> bool:
        """Check for a local semantic anchor that suggests a real numeric enum."""
        if len(items) < self.config.min_item_count:
            return False

        anchor_phrases = ("事件状态", "风险等级", "事件等级", "数据格式")
        if any(anchor in text for anchor in anchor_phrases):
            return True

        # Also accept obvious short numeric lists when the values themselves are enum-like.
        if len(items) >= 3:
            short_values = sum(1 for item in items if len(item.value.strip()) <= 10)
            if short_values >= 3:
                return True

        return False

    def _has_schema_row_anchor(
        self,
        text: str,
        title_hint: Optional[str],
        items: List[EnumItem],
    ) -> bool:
        """Check for a flat schema row that exposes a real enum value domain."""
        if len(items) < self.config.min_item_count:
            return False

        schema_keywords = ("状态", "等级", "格式", "类型", "方式", "模式", "级别")
        if title_hint and any(keyword in title_hint for keyword in schema_keywords):
            return True

        for line in text.split("\n"):
            stripped = line.strip()
            if not stripped:
                continue
            if not any(keyword in stripped for keyword in schema_keywords):
                continue
            if re.search(r"\b(?:string|int|timestamp|float|json_string|sting|bool|boolean|text|number)\b", stripped, re.I):
                return True

        return False

    def _extract_candidate_text(
        self,
        normalized_text: str,
        pattern_type: str,
        source_rule: str,
        items: List[EnumItem],
    ) -> str:
        """Shrink candidate text to the matched snippet when possible."""
        lines = [line.strip() for line in normalized_text.split("\n") if line.strip()]

        if source_rule == "compact":
            for line in lines:
                if all(item.value in line for item in items) and re.search(r"[、,/，]", line):
                    return line
            return lines[0] if lines else normalized_text

        if pattern_type == "numeric_enum":
            matched_indices = [
                index for index, line in enumerate(lines)
                if (
                    self.numeric_inline_colon_pattern.findall(line)
                    or self.numeric_inline_dot_pattern.findall(line)
                    or self.numeric_pattern.match(line)
                )
            ]
            matched_lines = [lines[index] for index in matched_indices]
            for index in matched_indices:
                for neighbor in range(index - 3, index + 4):
                    if neighbor < 0 or neighbor >= len(lines) or neighbor in matched_indices:
                        continue
                    neighbor_line = lines[neighbor]
                    if any(keyword in neighbor_line for keyword in ("状态", "等级", "格式", "类型", "方式", "模式", "级别", "风险")):
                        matched_lines.append(neighbor_line)
            if matched_lines:
                deduped_lines: List[str] = []
                for line in matched_lines:
                    if line not in deduped_lines:
                        deduped_lines.append(line)
                return "\n".join(deduped_lines)

        if pattern_type == "keyvalue_enum":
            matched_lines = [
                line for line in lines
                if self.keyvalue_pattern.match(line)
            ]
            if matched_lines:
                return "\n".join(matched_lines)

        if pattern_type == "table_enum":
            matched_lines = [
                line for line in lines
                if self.table_pattern.match(line)
            ]
            if matched_lines:
                return "\n".join(matched_lines)

        if pattern_type == "schema_row_enum":
            matched_lines = []
            for line in lines:
                if not any(item.value in line for item in items):
                    continue
                if re.search(r"\b(?:string|int|timestamp|float|json_string|sting|bool|boolean|text|number)\b", line, re.I):
                    matched_lines.append(line)
            if matched_lines:
                deduped_lines: List[str] = []
                for line in matched_lines:
                    if line not in deduped_lines:
                        deduped_lines.append(line)
                return "\n".join(deduped_lines)

        return normalized_text

    def _extract_compact_title_hint(self, text: str) -> Optional[str]:
        """Extract a compact title hint from a short enum line."""
        first_line = text.split("\n", 1)[0].strip()
        if not first_line:
            return None

        prefix = re.split(r"\s+", first_line, maxsplit=1)[0].strip("：:、/，,")
        if 0 < len(prefix) <= self.config.max_title_hint_length:
            return prefix
        return None

    def _should_reject_temporal_numeric_candidate(self, items: List[EnumItem]) -> bool:
        """Reject numeric candidates that are purely time/date/version noise."""
        if not items:
            return False

        temporal_like_count = sum(
            1
            for item in items
            if self._is_temporal_or_version_value(item.value)
        )
        return temporal_like_count == len(items)

    def _has_compact_enum_anchor(self, text: str, items: List[EnumItem]) -> bool:
        """Check for a local compact-enum anchor around a short delimited list."""
        if len(items) < self.config.min_item_count:
            return False

        item_values = [item.value.strip() for item in items if item.value.strip()]
        if len(item_values) < self.config.min_item_count:
            return False

        keyword_patterns = ("状态", "等级", "格式", "类型", "方式", "模式", "级别")
        trigger_patterns = ("分别为", "分别是", "包括", "包含", "支持", "有", "为", "是", "如下")

        for line in (line.strip() for line in text.split("\n") if line.strip()):
            if not any(keyword in line for keyword in keyword_patterns):
                continue
            if not any(trigger in line for trigger in trigger_patterns):
                continue

            lowered_line = line.lower()
            if self._contains_documentary_markers(lowered_line, strict=True):
                continue

            if any(value in line for value in item_values):
                return True

            if re.search(r"[、,/，]", line):
                return True

        return False

    def _detect_numeric_enum(self, text: str) -> Optional[List[EnumItem]]:
        """Detect numeric enum items from normalized multi-line text."""
        items: List[EnumItem] = []

        for line in text.split("\n"):
            stripped_line = line.strip()
            if not stripped_line:
                continue

            inline_matches = self.numeric_inline_colon_pattern.findall(stripped_line)
            if inline_matches:
                items.extend(
                    EnumItem(key=key.strip(), value=value.strip())
                    for key, value in inline_matches
                    if key.strip() and value.strip()
                )
                continue

            inline_dot_matches = self.numeric_inline_dot_pattern.findall(stripped_line)
            if inline_dot_matches:
                items.extend(
                    EnumItem(key=key.strip(), value=value.strip())
                    for key, value in inline_dot_matches
                    if key.strip() and value.strip()
                )
                continue

            line_match = self.numeric_pattern.match(stripped_line)
            if line_match:
                key, value = line_match.groups()
                if key.strip() and value.strip():
                    value_text = value.strip()
                    if value_text[:1].isdigit():
                        continue
                    items.append(EnumItem(key=key.strip(), value=value_text))

        if len(items) < self.config.min_item_count:
            return None
        return items

    def _detect_keyvalue_enum(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> Optional[List[EnumItem]]:
        """Detect key-value enum items from normalized multi-line text."""
        if node is not None:
            block_types = set(self._get_block_types(node))
            title_hint = self._extract_title_hint(node)
            if "paragraph" in block_types and not block_types.intersection({"list", "table", "title"}):
                if title_hint is None or self._is_generic_title_hint(title_hint):
                    return None
            if self._contains_documentary_markers(text, strict=True):
                if title_hint is None or self._is_generic_title_hint(title_hint):
                    return None

        matches = self.keyvalue_pattern.findall(text)
        items = [
            EnumItem(key=key.strip(), value=value.strip())
            for key, value in matches
            if key.strip() and value.strip()
        ]
        if len(items) < self.config.min_item_count:
            return None
        return items

    def _detect_table_enum(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> Optional[List[EnumItem]]:
        """Detect enum items from simple pipe-separated tables."""
        block_types = self._get_block_types(node)
        if node is not None and "table" not in block_types and "|" not in text:
            return None

        rows = self.table_pattern.findall(text)
        if len(rows) < self.config.min_item_count + 1:
            return None

        items: List[EnumItem] = []
        for row_index, (left, right) in enumerate(rows):
            key = left.strip()
            value = right.strip()
            if not key or not value:
                continue
            if row_index == 0 and self._looks_like_table_header(key, value):
                continue
            items.append(EnumItem(key=key, value=value))

        if len(items) < self.config.min_item_count:
            return None
        return items

    def _detect_short_list_enum(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> Optional[List[EnumItem]]:
        """Detect compact list-style enums without explicit keys."""
        if node is not None and not self._is_list_like_node(node):
            title_hint = self._extract_title_hint(node)
            if title_hint is None or self._is_generic_title_hint(title_hint):
                return None

        if self._contains_documentary_markers(text, strict=True):
            title_hint = self._extract_title_hint(node) if node is not None else None
            if title_hint is None or self._is_generic_title_hint(title_hint):
                return None

        lines = [line.strip() for line in text.split("\n") if line.strip()]
        title_hint = self._extract_title_hint(node) if node is not None else None
        if title_hint and lines and lines[0] == title_hint and len(lines) > self.config.short_list_min_length:
            lines = lines[1:]

        if len(lines) < self.config.short_list_min_length:
            return None

        filtered_lines = [
            line for line in lines
            if len(line) <= self.config.short_list_max_item_length
            and not re.search(r"[：:|]", line)
        ]
        if len(filtered_lines) != len(lines):
            return None

        unique_lines = {line for line in filtered_lines}
        if len(unique_lines) < self.config.min_item_count:
            return None

        return [
            EnumItem(key=str(index), value=line)
            for index, line in enumerate(filtered_lines, start=1)
        ]

    def _detect_schema_row_enums(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> List[Tuple[List[EnumItem], str, str]]:
        """Detect flattened schema rows that contain slash-delimited enum values."""
        if node is None:
            return []
        schema_row_pattern = re.compile(
            r"^\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+"
            r"(?P<field_type>string|int|timestamp|float|json_string|sting|bool|boolean|text|number)\s+"
            r"(?P<label>.+?)\s+"
            r"(?P<values>[^/\n]+(?:\s*/\s*[^/\n]+)+)\s*$",
            re.IGNORECASE,
        )
        semantic_label_pattern = re.compile(
            r"(事件状态|风险等级|事件等级|数据格式|状态|等级|格式|类型|方式|模式|级别)"
        )
        noisy_field_pattern = re.compile(
            r"(time|date|version|path|url|host|ip|port|solution|description)",
            re.IGNORECASE,
        )

        results: List[Tuple[List[EnumItem], str, str]] = []

        for line in (line.strip() for line in text.split("\n") if line.strip()):
            match = schema_row_pattern.match(line)
            if not match:
                continue

            field_name = match.group("field").strip()
            label = match.group("label").strip()
            values_text = match.group("values").strip()

            if noisy_field_pattern.search(field_name):
                continue
            if semantic_label_pattern.search(label) is None and not any(
                keyword in field_name.lower()
                for keyword in ("level", "state", "format", "type", "mode", "status")
            ):
                continue

            values = [
                value.strip(" \t：:、,，/。")
                for value in re.split(r"\s*/\s*", values_text)
                if value.strip()
            ]
            if len(values) < self.config.min_item_count:
                continue
            if any(not self._item_value_is_enum_like(value) for value in values):
                continue

            items = [
                EnumItem(key=str(index), value=value)
                for index, value in enumerate(values, start=1)
            ]
            results.append((items, field_name, line))

        return results

    def _detect_compact_delimited_enum(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> Optional[List[EnumItem]]:
        """Detect compact enum values split by punctuation on a single line."""
        keywords = ("状态", "等级", "格式", "类型", "方式", "模式", "级别")
        triggers = ("分别为", "分别是", "包括", "包含", "支持", "有", "为", "是", "如下")
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        for line in lines:
            if not any(keyword in line for keyword in keywords):
                continue

            tail = None
            for trigger in triggers:
                trigger_index = line.rfind(trigger)
                if trigger_index == -1:
                    continue
                candidate_tail = line[trigger_index + len(trigger):].strip(" \t：:、,，/。")
                if candidate_tail and re.search(r"[、,/，]", candidate_tail):
                    tail = candidate_tail
                    break
            if tail is None:
                continue

            values = [
                segment.strip(" \t。、,，/")
                for segment in re.split(r"[、,/，]", tail)
                if segment.strip()
            ]
            if len(values) < self.config.min_item_count:
                continue
            if any(len(value) > self.config.short_list_max_item_length for value in values):
                continue
            if any(value[:1].isdigit() for value in values):
                continue
            if any(not self._item_value_is_enum_like(value) for value in values):
                continue

            return [
                EnumItem(key=str(index), value=value)
                for index, value in enumerate(values, start=1)
            ]

        return None

    def _extract_title_hint(self, node: TextNode) -> Optional[str]:
        """Extract a lightweight title hint from node metadata or text."""
        title = node.metadata.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()

        first_line = node.text.split("\n", 1)[0].strip()
        if (
            0 < len(first_line) <= 30
            and "|" not in first_line
            and not self.numeric_pattern.match(first_line)
            and not self.keyvalue_pattern.match(first_line)
            and not self._is_generic_title_hint(first_line)
        ):
            return first_line

        semantic_hints = ("风险等级", "事件状态", "数据格式", "事件等级")
        for hint in semantic_hints:
            if hint in node.text:
                return hint
        return None

    def _score_candidate(
        self,
        node: TextNode,
        items: List[EnumItem],
        pattern_type: str,
    ) -> float:
        """Compute a small, stable confidence score for a candidate."""
        title_hint = self._extract_title_hint(node)
        score = 0.45
        score += min(0.2, 0.05 * len(items))

        if pattern_type == "numeric_enum":
            score += 0.2
        elif pattern_type == "keyvalue_enum":
            score += 0.15
        elif pattern_type == "table_enum":
            score += 0.2
        elif pattern_type == "short_list_enum":
            score += 0.05
        elif pattern_type == "schema_row_enum":
            score += 0.15

        if title_hint:
            score += 0.05

        block_types = self._get_block_types(node)
        if "table" in block_types:
            score += 0.05
        if "list" in block_types:
            score += 0.05
        if len(node.metadata.get("source_block_ids", [])) > 1:
            score += 0.05

        return max(0.0, min(1.0, score))

    def _get_block_types(self, node: Optional[TextNode]) -> List[str]:
        """Return normalized block types from Stage 2 metadata."""
        if node is None:
            return []

        block_types = node.metadata.get("block_types", [])
        if isinstance(block_types, list):
            normalized = [str(block_type) for block_type in block_types if block_type]
            if normalized:
                return normalized

        block_type = node.metadata.get("block_type")
        return [str(block_type)] if block_type else []

    def _is_list_like_node(self, node: TextNode) -> bool:
        """Check whether metadata suggests a list-like node."""
        block_types = set(self._get_block_types(node))
        return bool(block_types.intersection({"list", "title"})) or node.metadata.get("block_type") == "list"

    def _looks_like_table_header(self, key: str, value: str) -> bool:
        """Heuristically detect common enum table headers."""
        header_pairs = {
            ("value", "mapping"),
            ("key", "value"),
            ("code", "label"),
            ("编号", "含义"),
            ("值", "映射"),
        }
        lowered_pair = (key.lower(), value.lower())
        return lowered_pair in header_pairs

    def _filter_items(self, items: List[EnumItem]) -> List[EnumItem]:
        """Remove enum items that contain empty keys or values."""
        return [
            item for item in items
            if item.key.strip() and item.value.strip()
        ]

    def _passes_filters(self, items: List[EnumItem], confidence: float) -> bool:
        """Check the minimum item-count and confidence thresholds."""
        return (
            len(items) >= self.config.min_item_count
            and confidence >= self.config.min_confidence
        )

    def _dedupe_candidates(self, candidates: List[EnumCandidate]) -> List[EnumCandidate]:
        """Deduplicate candidates while keeping the highest-confidence result."""
        deduped: Dict[str, EnumCandidate] = {}

        for candidate in candidates:
            item_signature = tuple((item.key, item.value) for item in candidate.items)
            source_block_ids = tuple(candidate.metadata.get("source_block_ids", []))
            context_key = (
                candidate.pattern_type,
                candidate.title_hint or "",
                candidate.parent_id or "",
                candidate.page_number or 0,
                source_block_ids,
            )
            dedupe_key = f"{context_key}:{item_signature}"
            existing = deduped.get(dedupe_key)
            if existing is None or candidate.confidence > existing.confidence:
                deduped[dedupe_key] = candidate

        return sorted(
            deduped.values(),
            key=lambda candidate: (
                candidate.page_number or 0,
                candidate.title_hint or "",
                candidate.pattern_type,
                candidate.candidate_id,
            ),
        )

    def _candidate_to_dict(self, candidate: EnumCandidate) -> Dict[str, object]:
        """Convert a candidate to a JSON-serializable dictionary."""
        return {
            "candidate_id": candidate.candidate_id,
            "node_id": candidate.node_id,
            "text": candidate.text,
            "pattern_type": candidate.pattern_type,
            "items": [
                {"key": item.key, "value": item.value}
                for item in candidate.items
            ],
            "page_number": candidate.page_number,
            "file_path": candidate.file_path,
            "file_type": candidate.file_type,
            "parent_id": candidate.parent_id,
            "title_hint": candidate.title_hint,
            "confidence": candidate.confidence,
            "metadata": candidate.metadata,
        }

    def _build_candidate(
        self,
        node: TextNode,
        normalized_text: str,
        pattern_type: str,
        items: List[EnumItem],
        confidence: float,
        title_hint: Optional[str] = None,
    ) -> EnumCandidate:
        """Build an enum candidate from a matched node."""
        candidate_source = f"{node.node_id}:{pattern_type}:{normalized_text}"
        candidate_id = hashlib.md5(candidate_source.encode("utf-8")).hexdigest()[:12]
        if title_hint is None:
            title_hint = self._extract_title_hint(node)
        return EnumCandidate(
            candidate_id=f"candidate_{candidate_id}",
            node_id=node.node_id,
            text=normalized_text,
            pattern_type=pattern_type,
            items=items,
            page_number=node.page_number,
            file_path=node.file_path,
            file_type=node.file_type,
            parent_id=node.parent_id,
            title_hint=title_hint,
            confidence=confidence,
            metadata={
                "block_type": node.metadata.get("block_type"),
                "block_types": node.metadata.get("block_types", []),
                "source_block_ids": node.metadata.get("source_block_ids", []),
                "match_count": len(items),
                "detector_version": self.config.detector_version,
            },
        )

    def _match_candidate(
        self,
        node: TextNode,
        normalized_text: str,
    ) -> Optional[Tuple[str, List[EnumItem], str]]:
        """Try the currently supported detection rules in order."""
        compact_items = self._detect_compact_delimited_enum(normalized_text, node=node)
        if compact_items is not None:
            return ("short_list_enum", compact_items, "compact")

        numeric_items = self._detect_numeric_enum(normalized_text)
        if numeric_items is not None:
            return ("numeric_enum", numeric_items, "numeric")

        keyvalue_items = self._detect_keyvalue_enum(normalized_text, node=node)
        if keyvalue_items is not None:
            return ("keyvalue_enum", keyvalue_items, "keyvalue")

        table_items = self._detect_table_enum(normalized_text, node=node)
        if table_items is not None:
            return ("table_enum", table_items, "table")

        short_list_items = self._detect_short_list_enum(normalized_text, node=node)
        if short_list_items is not None:
            return ("short_list_enum", short_list_items, "short_list")

        return None

    def _detect_candidate_specs(
        self,
        node: TextNode,
        normalized_text: str,
    ) -> List[Tuple[str, List[EnumItem], str, Optional[str], str]]:
        """Collect all candidate specs for a node, including flattened schema rows."""
        specs: List[Tuple[str, List[EnumItem], str, Optional[str], str]] = []

        for items, title_hint, candidate_text in self._detect_schema_row_enums(normalized_text, node=node):
            specs.append(("schema_row_enum", items, "schema_row", title_hint, candidate_text))

        if specs:
            return specs

        match = self._match_candidate(node, normalized_text)
        if match is not None:
            pattern_type, items, source_rule = match
            specs.append((pattern_type, items, source_rule, None, normalized_text))

        return specs

    def detect_node(self, node: TextNode) -> Optional[EnumCandidate]:
        """Inspect a single node and return an enum candidate when rules match."""
        normalized_text = self.normalize_candidate_text(node.text)
        if not normalized_text:
            return None

        specs = self._detect_candidate_specs(node, normalized_text)
        if not specs:
            return None

        pattern_type, items, source_rule, title_hint_override, candidate_text_override = specs[0]
        items = self._filter_items(items)
        title_hint = self._extract_title_hint(node)
        if pattern_type == "numeric_enum" and self._should_reject_temporal_numeric_candidate(items):
            return None
        if not self._looks_like_enum_section(node, normalized_text, items, pattern_type):
            return None
        confidence = self._score_candidate(
            node=node,
            items=items,
            pattern_type=pattern_type,
        )
        if not self._passes_filters(items, confidence):
            return None

        candidate_text = self._extract_candidate_text(
            normalized_text=candidate_text_override or normalized_text,
            pattern_type=pattern_type,
            source_rule=source_rule,
            items=items,
        )
        if source_rule == "compact":
            compact_title = self._extract_compact_title_hint(candidate_text)
            if compact_title:
                title_hint = compact_title
        if title_hint_override:
            title_hint = title_hint_override

        candidate = self._build_candidate(
            node=node,
            normalized_text=candidate_text,
            pattern_type=pattern_type,
            items=items,
            confidence=confidence,
            title_hint=title_hint,
        )
        return candidate

    def detect_collection(self, collection: NodeCollection) -> List[EnumCandidate]:
        """Inspect a node collection and gather all non-empty enum candidates."""
        candidates: List[EnumCandidate] = []

        for node in collection.nodes:
            normalized_text = self.normalize_candidate_text(node.text)
            if not normalized_text:
                continue

            for pattern_type, items, source_rule, title_hint_override, candidate_text_override in self._detect_candidate_specs(node, normalized_text):
                filtered_items = self._filter_items(items)
                if pattern_type == "numeric_enum" and self._should_reject_temporal_numeric_candidate(filtered_items):
                    continue
                if not self._looks_like_enum_section(node, normalized_text, filtered_items, pattern_type):
                    continue
                confidence = self._score_candidate(
                    node=node,
                    items=filtered_items,
                    pattern_type=pattern_type,
                )
                if not self._passes_filters(filtered_items, confidence):
                    continue

                candidate_text = self._extract_candidate_text(
                    normalized_text=candidate_text_override or normalized_text,
                    pattern_type=pattern_type,
                    source_rule=source_rule,
                    items=filtered_items,
                )
                title_hint = self._extract_title_hint(node)
                if source_rule == "compact":
                    compact_title = self._extract_compact_title_hint(candidate_text)
                    if compact_title:
                        title_hint = compact_title
                if title_hint_override:
                    title_hint = title_hint_override

                candidate = self._build_candidate(
                    node=node,
                    normalized_text=candidate_text,
                    pattern_type=pattern_type,
                    items=filtered_items,
                    confidence=confidence,
                    title_hint=title_hint,
                )
                candidates.append(candidate)

        return self._dedupe_candidates(candidates)

    def save_candidates(self, candidates: List[EnumCandidate], path: str) -> None:
        """Save enum candidates to a JSON file for Stage 3 debugging."""
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [self._candidate_to_dict(candidate) for candidate in candidates]
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
