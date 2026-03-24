"""Stage 3 enum candidate detector with basic numeric and key-value rules."""

import hashlib
import json
import re
import unicodedata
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

    def _is_semantic_enum_heading(self, line: str) -> bool:
        """Check whether a short line likely starts an enum subsection."""
        stripped = line.strip()
        if not stripped:
            return False
        if len(stripped) > 40:
            return False
        if any(symbol in stripped for symbol in ("：", ":", "|", "/", "，", ",")):
            return False

        heading_pattern = re.compile(
            r"^(?:\d+\s*)?(?:事件状态|风险等级|事件等级|数据格式|事件枚举表|状态|等级|格式|类型|方式|模式|级别)(?:\b|$)"
        )
        if heading_pattern.match(stripped):
            return True

        return False

    def _split_semantic_sections(self, text: str) -> List[str]:
        """Split a node into smaller sections based on semantic headings."""
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        if len(lines) < 2:
            return [text]

        sections: List[List[str]] = []
        current_section: List[str] = []
        found_heading = False

        for line in lines:
            if self._is_semantic_enum_heading(line):
                found_heading = True
                if current_section:
                    sections.append(current_section)
                current_section = [line]
                continue

            if current_section:
                current_section.append(line)

        if current_section:
            sections.append(current_section)

        if not found_heading:
            return [text]

        return ["\n".join(section) for section in sections if section]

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
        title_hint_override: Optional[str] = None,
    ) -> bool:
        """Apply coarse structural filters before building a candidate."""
        title_hint = title_hint_override or self._extract_title_hint(node)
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

        status_code_table = (
            pattern_type == "numeric_enum"
            and (
                (title_hint and "返回码" in title_hint)
                or "返回码" in normalized_text
                or "状态码含义" in normalized_text
            )
        )

        if not status_code_table and any(not self._item_value_is_enum_like(item.value) for item in items):
            return False

        return True

    def _has_numeric_enum_anchor(self, text: str, items: List[EnumItem]) -> bool:
        """Check for a local semantic anchor that suggests a real numeric enum."""
        if len(items) < self.config.min_item_count:
            return False

        anchor_phrases = ("事件状态", "风险等级", "事件等级", "数据格式")
        if any(anchor in text for anchor in anchor_phrases):
            return True
        if "返回码" in text and "状态码含义" in text:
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

        schema_keywords = (
            "状态",
            "等级",
            "格式",
            "类型",
            "方式",
            "模式",
            "级别",
            "结果",
            "枚举表",
            "表",
            "level",
            "state",
            "format",
            "type",
            "mode",
            "status",
            "result",
            "action",
            "access",
            "client",
            "device",
            "browser",
            "auth",
            "runmode",
        )
        if title_hint:
            lowered_title = title_hint.lower()
            if any(keyword in title_hint or keyword.lower() in lowered_title for keyword in schema_keywords):
                return True

        for line in text.split("\n"):
            stripped = line.strip()
            if not stripped:
                continue
            lowered_stripped = stripped.lower()
            if not any(keyword in stripped or keyword.lower() in lowered_stripped for keyword in schema_keywords):
                continue
            if re.search(r"\b(?:string|int|timestamp|float|json_string|sting|bool|boolean|text|number)\b", stripped, re.I):
                return True
            if re.search(r"\d+(?:\.\d+)?\s*[.:：]", stripped):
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

    def _detect_status_code_table_enums(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> List[Tuple[List[EnumItem], str, str]]:
        """Detect flattened status-code tables such as 返回码 / 状态码含义."""
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        if len(lines) < self.config.min_item_count + 1:
            return []

        if "返回码" not in text or "状态码含义" not in text:
            return []

        header_index = None
        for index, line in enumerate(lines):
            if "返回码" in line and "状态码含义" in line:
                header_index = index
                break
        if header_index is None:
            return []

        def clean_desc(desc: str) -> str:
            cleaned = unicodedata.normalize("NFKC", desc).strip()
            cleaned = re.sub(r"^(?:备注|仅用户侧|用户侧和审计)\s*", "", cleaned)
            cleaned = re.sub(r"\s*(?:备注|仅用户侧|用户侧和审计)\s*$", "", cleaned)
            return cleaned.strip(" \t：:、,，/。")

        items: List[EnumItem] = []
        pending_code: Optional[str] = None

        for line in lines[header_index + 1:]:
            if re.fullmatch(r"(?:备注\s*)?\d{4}", line):
                pending_code = re.search(r"\d{4}", line).group(0)
                continue

            start_match = re.match(r"^(?:备注\s*)?(?P<code>\d{4})\s+(?P<desc>.+)$", line)
            if start_match:
                code = start_match.group("code")
                desc = clean_desc(start_match.group("desc"))
                if desc:
                    items.append(EnumItem(key=code, value=desc))
                pending_code = None
                continue

            end_match = re.match(r"^(?:备注\s*)?(?P<desc>.+?)\s+(?P<code>\d{4})$", line)
            if end_match:
                pending_code = end_match.group("code")
                continue

            if pending_code:
                desc = clean_desc(line)
                if desc and not re.fullmatch(r"\d{4}", desc):
                    items.append(EnumItem(key=pending_code, value=desc))
                pending_code = None

        if len(items) < self.config.min_item_count:
            return []

        candidate_text = "\n".join(lines[header_index:])
        return [(items, "返回码", candidate_text)]

    def _detect_schema_row_enums(
        self,
        text: str,
        node: Optional[TextNode] = None,
    ) -> List[Tuple[List[EnumItem], str, str]]:
        """Detect flattened schema rows that contain slash-delimited enum values."""
        if node is None:
            return []
        inline_schema_pattern = re.compile(
            r"^\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+"
            r"(?P<label>.*?)"
            r"(?P<values>(?:\d+(?:\.\d+)?\s*[.:：]\s*[^；;\n]+(?:[；;]\s*\d+(?:\.\d+)?\s*[.:：]\s*[^；;\n]+)+))\s*$",
            re.IGNORECASE,
        )
        schema_row_pattern = re.compile(
            r"^\s*(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+"
            r"(?P<field_type>string|int|timestamp|float|json_string|sting|bool|boolean|text|number)\s+"
            r"(?P<label>.+?)\s+"
            r"(?P<values>[^/\n]+(?:\s*/\s*[^/\n]+)+)\s*$",
            re.IGNORECASE,
        )
        semantic_label_pattern = re.compile(
            r"(事件状态|风险等级|事件等级|数据格式|状态|等级|格式|类型|方式|模式|级别|结果)"
        )
        noisy_field_pattern = re.compile(
            r"(time|date|version|path|url|host|ip|port|solution|description)",
            re.IGNORECASE,
        )
        header_field_pattern = re.compile(r"^(字段名|字段|field|name|key)$", re.IGNORECASE)
        header_type_pattern = re.compile(r"^(类型|type)$", re.IGNORECASE)
        header_desc_pattern = re.compile(r"^(说明|描述|description)$", re.IGNORECASE)
        header_example_pattern = re.compile(r"^(示例|example|examples|值域|取值)$", re.IGNORECASE)

        results: List[Tuple[List[EnumItem], str, str]] = []

        lines = [line.strip() for line in text.split("\n") if line.strip()]
        value_marker_pattern = re.compile(r"\d+(?:\.\d+)?\s*[.:：]")
        field_token_pattern = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

        def parse_value_entries(values_text: str) -> List[Tuple[str, str]]:
            normalized_values = unicodedata.normalize("NFKC", values_text).strip()
            if not normalized_values:
                return []

            candidate_values = [
                part.strip(" \t：:、,，/。")
                for part in re.split(
                    r"[；;]\s*|(?<=[^\d；;])(?=\d+(?:\.\d+)?\s*[.:：])",
                    normalized_values,
                )
                if part.strip()
            ]
            parsed_values: List[Tuple[str, str]] = []
            for value in candidate_values:
                value_match = re.match(r"^(\d+(?:\.\d+)?)\s*[.:：]\s*(.+)$", value)
                if not value_match:
                    continue
                key, label_value = value_match.groups()
                key = key.strip()
                label_value = label_value.strip(" \t：:、,，/。")
                if not key or not label_value:
                    continue
                parsed_values.append((key, label_value))
            if parsed_values:
                return parsed_values

            simple_values = [
                part.strip(" \t：:、,，/。")
                for part in re.split(r"[／/、,，；;]\s*", normalized_values)
                if part.strip()
            ]
            if len(simple_values) < self.config.min_item_count:
                return []

            return [
                (str(index), value)
                for index, value in enumerate(simple_values, start=1)
                if value
            ]
            return parsed_values

        def parse_schema_line(candidate_line: str) -> Optional[Tuple[List[EnumItem], str, str]]:
            candidate_line = unicodedata.normalize("NFKC", candidate_line).strip()
            match = schema_row_pattern.match(candidate_line) or inline_schema_pattern.match(candidate_line)
            field_name = ""
            label = ""
            values_text = ""
            if not match:
                values_match = value_marker_pattern.search(candidate_line)
                if values_match is None:
                    return None

                prefix = candidate_line[: values_match.start()].strip()
                tokens = field_token_pattern.findall(prefix)
                if not tokens:
                    return None
                field_name = tokens[-1].strip()
                label = prefix[: prefix.rfind(field_name)].strip(" \t：:、,，/。")
                values_text = candidate_line[values_match.start():].strip()
            else:
                field_name = match.group("field").strip()
                label = match.group("label").strip()
                values_text = match.group("values").strip()

            if noisy_field_pattern.search(field_name):
                return None
            if semantic_label_pattern.search(label) is None and not any(
                keyword in field_name.lower()
                for keyword in ("level", "state", "format", "type", "mode", "status", "result", "action", "access", "client", "device", "browser", "auth", "runmode")
            ):
                return None

            parsed_values = parse_value_entries(values_text)
            if len(parsed_values) < self.config.min_item_count:
                return None
            if any(not self._item_value_is_enum_like(value) for _key, value in parsed_values):
                return None

            items = [EnumItem(key=key, value=value) for key, value in parsed_values]
            return (items, field_name, candidate_line)

        def parse_multiline_numeric_schema(start_index: int) -> Optional[Tuple[List[EnumItem], str, str, int]]:
            start_line = unicodedata.normalize("NFKC", lines[start_index]).strip()
            field_match = re.match(r"^(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+(?P<label>.+)$", start_line)
            if field_match is None:
                return None

            field_name = field_match.group("field").strip()
            label = field_match.group("label").strip()
            if noisy_field_pattern.search(field_name):
                return None
            if semantic_label_pattern.search(label) is None and not any(
                keyword in field_name.lower()
                for keyword in ("level", "state", "format", "type", "mode", "status", "result", "action", "access", "client", "device", "browser", "auth", "runmode", "passwd")
            ):
                return None

            block_lines = [start_line]
            last_numeric_index: Optional[int] = None
            for offset in range(1, 10):
                current_index = start_index + offset
                if current_index >= len(lines):
                    break
                current_line = unicodedata.normalize("NFKC", lines[current_index]).strip()
                if not current_line:
                    continue
                if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s+", current_line) and offset > 1:
                    break
                if any(marker in current_line for marker in ("字段", "字段含义", "备注", "无需过滤")):
                    break

                block_lines.append(current_line)
                if (
                    self.numeric_pattern.match(current_line)
                    or self.numeric_inline_colon_pattern.findall(current_line)
                    or self.numeric_inline_dot_pattern.findall(current_line)
                ):
                    last_numeric_index = len(block_lines) - 1

            if last_numeric_index is None:
                return None

            candidate_block_lines = block_lines[: last_numeric_index + 1]
            parsed_pairs: List[Tuple[str, str]] = []
            current_key: Optional[str] = None
            current_value_parts: List[str] = []

            for block_line in candidate_block_lines[1:]:
                numeric_match = self.numeric_pattern.match(block_line)
                if numeric_match is not None:
                    if current_key is not None and current_value_parts:
                        parsed_pairs.append((current_key, "".join(current_value_parts).strip()))
                    current_key = numeric_match.group(1).strip()
                    current_value_parts = [numeric_match.group(2).strip()]
                    continue

                inline_matches = self.numeric_inline_colon_pattern.findall(block_line)
                if inline_matches:
                    if current_key is not None and current_value_parts:
                        parsed_pairs.append((current_key, "".join(current_value_parts).strip()))
                    current_key = None
                    current_value_parts = []
                    for key, value in inline_matches:
                        parsed_pairs.append((key.strip(), value.strip()))
                    continue

                if current_key is not None:
                    continuation = block_line.strip(" \t：:、,，/。")
                    if continuation:
                        current_value_parts.append(continuation)

            if current_key is not None and current_value_parts:
                parsed_pairs.append((current_key, "".join(current_value_parts).strip()))

            parsed_items = [
                EnumItem(key=key, value=value)
                for key, value in parsed_pairs
                if key and value
            ]
            if len(parsed_items) < self.config.min_item_count:
                return None
            if any(not self._item_value_is_enum_like(item.value) for item in parsed_items):
                return None

            candidate_block = "\n".join(candidate_block_lines)
            return (parsed_items, field_name, candidate_block, start_index + last_numeric_index)

        def parse_multiline_short_value_schema(start_index: int) -> Optional[Tuple[List[EnumItem], str, str, int]]:
            start_line = unicodedata.normalize("NFKC", lines[start_index]).strip()
            field_match = re.match(
                r"^(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+"
                r"(?P<label>.*?(?:类型|方式|模式|状态|等级|级别|结果))\s+"
                r"(?P<tail>.+)$",
                start_line,
            )
            if field_match is None:
                return None

            field_name = field_match.group("field").strip()
            label = field_match.group("label").strip()
            tail = field_match.group("tail").strip()
            if noisy_field_pattern.search(field_name):
                return None
            if semantic_label_pattern.search(label) is None and not any(
                keyword in field_name.lower()
                for keyword in ("type", "mode", "status", "state", "level", "result", "auth", "client", "device", "access", "account")
            ):
                return None

            next_field_inline_pattern = re.compile(
                r"\s+(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s+"
            )

            def extract_short_values(raw_text: str) -> List[str]:
                normalized = unicodedata.normalize("NFKC", raw_text).strip(" \t：:、,，/。")
                if not normalized:
                    return []
                parts = [
                    part.strip(" \t：:、,，/。")
                    for part in re.split(r"\s+|[／/、,，；;]+", normalized)
                    if part.strip()
                ]
                values: List[str] = []
                for part in parts:
                    if len(part) > self.config.short_list_max_item_length:
                        continue
                    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", part):
                        continue
                    if not self._item_value_is_enum_like(part):
                        continue
                    values.append(part)
                return values

            collected_values = extract_short_values(tail)
            if not collected_values:
                return None

            candidate_block_lines = [start_line]
            end_index = start_index
            for offset in range(1, 5):
                current_index = start_index + offset
                if current_index >= len(lines):
                    break
                current_line = unicodedata.normalize("NFKC", lines[current_index]).strip()
                if not current_line:
                    continue
                if any(marker in current_line for marker in ("字段", "字段含义", "备注", "无需过滤")):
                    break
                if re.match(r"^[A-Za-z_][A-Za-z0-9_]*\s+", current_line):
                    break

                stop_after_line = False
                value_portion = current_line
                inline_field_match = next_field_inline_pattern.search(current_line)
                if inline_field_match is not None:
                    value_portion = current_line[: inline_field_match.start()].strip()
                    stop_after_line = True

                values = extract_short_values(value_portion)
                if not values and stop_after_line:
                    break
                if not values:
                    continue

                collected_values.extend(values)
                candidate_block_lines.append(value_portion)
                end_index = current_index
                if stop_after_line:
                    break

            unique_values: List[str] = []
            for value in collected_values:
                if value not in unique_values:
                    unique_values.append(value)

            if len(unique_values) < self.config.min_item_count:
                return None

            items = [EnumItem(key=value, value=value) for value in unique_values]
            candidate_block = "\n".join(candidate_block_lines)
            return (items, field_name, candidate_block, end_index)

        for index, line in enumerate(lines):
            direct_match = parse_schema_line(line)
            if direct_match is not None:
                results.append(direct_match)
                continue

            if index + 1 < len(lines):
                combined_match = parse_schema_line(f"{line} {lines[index + 1]}")
                if combined_match is not None:
                    results.append(combined_match)
                    continue

            multiline_match = parse_multiline_numeric_schema(index)
            if multiline_match is not None:
                items, field_name, candidate_text, _end_index = multiline_match
                results.append((items, field_name, candidate_text))
                continue

            multiline_short_match = parse_multiline_short_value_schema(index)
            if multiline_short_match is not None:
                items, field_name, candidate_text, _end_index = multiline_short_match
                results.append((items, field_name, candidate_text))
                continue

        if results:
            return results

        # Support DOCX tables that are flattened into one line per cell.
        for header_index in range(0, max(0, len(lines) - 4)):
            if not (
                header_field_pattern.match(lines[header_index])
                and header_type_pattern.match(lines[header_index + 1])
                and header_desc_pattern.match(lines[header_index + 2])
                and header_example_pattern.match(lines[header_index + 3])
            ):
                continue

            row_index = header_index + 4
            while row_index + 3 < len(lines):
                field_name = lines[row_index].strip()
                field_type = lines[row_index + 1].strip()
                label = lines[row_index + 2].strip()
                values_text = lines[row_index + 3].strip()
                synthesized_line = (
                    f"{field_name} {field_type} {label} {values_text}"
                )
                match = schema_row_pattern.match(synthesized_line)
                if not match:
                    break

                field_name = match.group("field").strip()
                label = match.group("label").strip()
                values_text = match.group("values").strip()

                if noisy_field_pattern.search(field_name):
                    row_index += 4
                    continue
                if semantic_label_pattern.search(label) is None and not any(
                    keyword in field_name.lower()
                    for keyword in ("level", "state", "format", "type", "mode", "status")
                ):
                    row_index += 4
                    continue

                values = [
                    value.strip(" \t：:、,，/。")
                    for value in re.split(r"\s*/\s*", values_text)
                    if value.strip()
                ]
                if len(values) < self.config.min_item_count:
                    row_index += 4
                    continue
                if any(not self._item_value_is_enum_like(value) for value in values):
                    row_index += 4
                    continue

                items = [
                    EnumItem(key=value, value=value)
                    for value in values
                ]
                results.append((items, field_name, synthesized_line))
                row_index += 4

            if results:
                break

        if results:
            return results

        # Support DOCX tables where the field cell is merged with the "示例" header.
        row_field_pattern = re.compile(
            r"^(?:示例\s+)?([A-Za-z_][A-Za-z0-9_]*|[\u4e00-\u9fff][\u4e00-\u9fff0-9_]{1,29})$"
        )
        header_only_pattern = re.compile(
            r"^(字段名|字段|field|type|类型|说明|描述|示例|example|examples)$",
            re.IGNORECASE,
        )

        table_start_index: Optional[int] = None
        for index, line in enumerate(lines):
            if header_only_pattern.match(line) or "字段名" in line or "field" in line.lower():
                table_start_index = index
                break

        if table_start_index is None:
            return results

        index = table_start_index + 1
        while index + 2 < len(lines):
            current = lines[index].strip()
            if not current:
                index += 1
                continue
            if header_only_pattern.match(current):
                index += 1
                continue

            field_match = row_field_pattern.match(current)
            if not field_match:
                index += 1
                continue

            field_name = field_match.group(1).strip()
            field_type = lines[index + 1].strip()
            label_line = lines[index + 2].strip()
            synthesized_line = f"{field_name} {field_type} {label_line}"
            match = schema_row_pattern.match(synthesized_line)
            if not match:
                index += 1
                continue

            field_name = match.group("field").strip()
            label = match.group("label").strip()
            values_text = match.group("values").strip()

            if noisy_field_pattern.search(field_name):
                index += 3
                continue
            if semantic_label_pattern.search(label) is None and not any(
                keyword in field_name.lower()
                for keyword in ("level", "state", "format", "type", "mode", "status")
            ):
                index += 3
                continue

            values = [
                value.strip(" \t：:、,，/。")
                for value in re.split(r"\s*/\s*", values_text)
                if value.strip()
            ]
            if len(values) < self.config.min_item_count:
                index += 3
                continue
            if any(not self._item_value_is_enum_like(value) for value in values):
                index += 3
                continue

            items = [
                EnumItem(key=value, value=value)
                for value in values
            ]
            results.append((items, field_name, synthesized_line))
            index += 3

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
        semantic_title = node.metadata.get("semantic_title")
        if isinstance(semantic_title, str) and semantic_title.strip():
            return semantic_title.strip()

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

    def _looks_like_noise_schema_value_list(self, items: List[EnumItem]) -> bool:
        """Reject schema-row value lists that are really descriptive platform text."""
        if len(items) < self.config.min_item_count:
            return False

        values = [item.value.strip() for item in items if item.value.strip()]
        if len(values) < self.config.min_item_count:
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

    def _passes_filters(self, items: List[EnumItem], confidence: float) -> bool:
        """Check the minimum item-count and confidence thresholds."""
        return (
            len(items) >= self.config.min_item_count
            and confidence >= self.config.min_confidence
        )

    def _adjacent_nodes_share_context(self, left: TextNode, right: TextNode) -> bool:
        """Check whether adjacent nodes likely belong to the same split section."""
        if left.page_number != right.page_number:
            return False
        if left.parent_id != right.parent_id:
            return False

        left_chunk = left.metadata.get("chunk_index")
        right_chunk = right.metadata.get("chunk_index")
        if isinstance(left_chunk, int) and isinstance(right_chunk, int):
            return right_chunk == left_chunk + 1

        return True

    def _detect_cross_node_schema_candidates(
        self,
        collection: NodeCollection,
    ) -> List[EnumCandidate]:
        """Recover schema-row enums that were split across adjacent chunks."""
        candidates: List[EnumCandidate] = []

        for index in range(len(collection.nodes) - 1):
            left = collection.nodes[index]
            right = collection.nodes[index + 1]
            if not self._adjacent_nodes_share_context(left, right):
                continue

            combined_text = self.normalize_candidate_text(f"{left.text}\n{right.text}")
            if not combined_text:
                continue

            for items, title_hint, candidate_text in self._detect_schema_row_enums(combined_text, node=left):
                if not self._is_strong_schema_row_title_hint(title_hint):
                    continue
                filtered_items = self._filter_items(items)
                if not filtered_items:
                    continue
                if self._looks_like_noise_schema_value_list(filtered_items):
                    continue
                if not self._looks_like_enum_section(
                    left,
                    combined_text,
                    filtered_items,
                    "schema_row_enum",
                    title_hint_override=title_hint,
                ):
                    continue
                confidence = self._score_candidate(
                    node=left,
                    items=filtered_items,
                    pattern_type="schema_row_enum",
                )
                if not self._passes_filters(filtered_items, confidence):
                    continue

                candidate = self._build_candidate(
                    node=left,
                    normalized_text=self._extract_candidate_text(
                        normalized_text=candidate_text,
                        pattern_type="schema_row_enum",
                        source_rule="schema_row",
                        items=filtered_items,
                    ),
                    pattern_type="schema_row_enum",
                    items=filtered_items,
                    confidence=confidence,
                    title_hint=title_hint,
                )
                candidates.append(candidate)

        return candidates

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

    def _prune_redundant_page_title_candidates(
        self,
        candidates: List[EnumCandidate],
    ) -> List[EnumCandidate]:
        """Drop numeric page-title candidates shadowed by stronger schema-row fields."""
        schema_candidates = [
            candidate
            for candidate in candidates
            if candidate.pattern_type == "schema_row_enum"
            and self._is_strong_schema_row_title_hint(candidate.title_hint)
        ]
        if not schema_candidates:
            return candidates

        pruned: List[EnumCandidate] = []
        for candidate in candidates:
            if candidate.pattern_type != "numeric_enum":
                pruned.append(candidate)
                continue
            if not self._is_digit_prefixed_title_hint(candidate.title_hint):
                pruned.append(candidate)
                continue

            candidate_items = {(item.key, item.value) for item in candidate.items}
            shadowed = False
            for schema_candidate in schema_candidates:
                if candidate.page_number != schema_candidate.page_number:
                    continue
                if candidate.parent_id != schema_candidate.parent_id:
                    continue
                if self._candidate_items_shadowed_by_schema(candidate.items, schema_candidate.items):
                    shadowed = True
                    break

            if not shadowed:
                pruned.append(candidate)

        return pruned

    def _candidate_items_shadowed_by_schema(
        self,
        candidate_items: List[EnumItem],
        schema_items: List[EnumItem],
    ) -> bool:
        """Check whether a weaker candidate is covered by a stronger schema-row mapping."""
        if not candidate_items or not schema_items:
            return False

        schema_by_key = {item.key.strip(): item.value.strip() for item in schema_items if item.key.strip()}
        matched_count = 0

        for item in candidate_items:
            key = item.key.strip()
            value = item.value.strip()
            schema_value = schema_by_key.get(key)
            if not key or not value or not schema_value:
                return False
            if value == schema_value or value in schema_value or schema_value in value:
                matched_count += 1
                continue
            return False

        return matched_count == len(candidate_items)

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

        sections = self._split_semantic_sections(normalized_text)
        for section in sections:
            section_lines = [line.strip() for line in section.split("\n") if line.strip()]
            segment_title_hint = (
                section_lines[0]
                if section_lines and self._is_semantic_enum_heading(section_lines[0])
                else None
            )

            for items, title_hint, candidate_text in self._detect_schema_row_enums(section, node=node):
                specs.append(("schema_row_enum", items, "schema_row", title_hint, candidate_text))

            match = self._match_candidate(node, section)
            if match is not None:
                pattern_type, items, source_rule = match
                specs.append((pattern_type, items, source_rule, segment_title_hint, section))

        if not specs:
            for items, title_hint, candidate_text in self._detect_schema_row_enums(normalized_text, node=node):
                specs.append(("schema_row_enum", items, "schema_row", title_hint, candidate_text))

            if not specs:
                match = self._match_candidate(node, normalized_text)
                if match is not None:
                    pattern_type, items, source_rule = match
                    specs.append((pattern_type, items, source_rule, None, normalized_text))

        return specs

    def _is_digit_prefixed_title_hint(self, title_hint: Optional[str]) -> bool:
        """Return True when a title hint starts like a numbered section heading."""
        if not title_hint:
            return False
        return bool(re.match(r"^\s*\d+\b", title_hint.strip()))

    def _is_strong_schema_row_title_hint(self, title_hint: Optional[str]) -> bool:
        """Return True when a schema-row title hint looks like a real field name."""
        if not title_hint:
            return False

        stripped = title_hint.strip()
        if not stripped or self._is_digit_prefixed_title_hint(stripped):
            return False

        lowered = stripped.lower()
        if " " in stripped and "_" not in stripped:
            return False

        field_keywords = (
            "level",
            "state",
            "status",
            "type",
            "format",
            "mode",
            "result",
            "auth",
            "client",
            "device",
            "passwd",
            "risk",
            "event",
            "等级",
            "状态",
            "类型",
            "格式",
            "方式",
            "模式",
            "结果",
        )
        return any(keyword in lowered or keyword in stripped for keyword in field_keywords)

    def _prune_noisy_specs(
        self,
        node: TextNode,
        specs: List[Tuple[str, List[EnumItem], str, Optional[str], str]],
    ) -> List[Tuple[str, List[EnumItem], str, Optional[str], str]]:
        """Drop weak page-title numeric specs when a stronger schema-row field exists."""
        has_strong_schema_row = any(
            pattern_type == "schema_row_enum" and self._is_strong_schema_row_title_hint(title_hint)
            for pattern_type, _items, _source_rule, title_hint, _candidate_text in specs
        )
        if not has_strong_schema_row:
            return specs

        filtered_specs = [
            spec
            for spec in specs
            if not (
                spec[0] == "numeric_enum"
                and self._is_digit_prefixed_title_hint(spec[3] or self._extract_title_hint(node))
            )
        ]
        return filtered_specs or specs

    def detect_node(self, node: TextNode) -> Optional[EnumCandidate]:
        """Inspect a single node and return an enum candidate when rules match."""
        normalized_text = self.normalize_candidate_text(node.text)
        if not normalized_text:
            return None

        specs = self._prune_noisy_specs(node, self._detect_candidate_specs(node, normalized_text))
        if not specs:
            return None

        pattern_type, items, source_rule, title_hint_override, candidate_text_override = specs[0]
        items = self._filter_items(items)
        title_hint = self._extract_title_hint(node)
        if pattern_type == "numeric_enum" and self._should_reject_temporal_numeric_candidate(items):
            return None
        if pattern_type == "schema_row_enum" and self._looks_like_noise_schema_value_list(items):
            return None
        if not self._looks_like_enum_section(
            node,
            normalized_text,
            items,
            pattern_type,
            title_hint_override=title_hint_override,
        ):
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

            specs = self._prune_noisy_specs(node, self._detect_candidate_specs(node, normalized_text))
            for pattern_type, items, source_rule, title_hint_override, candidate_text_override in specs:
                filtered_items = self._filter_items(items)
                if pattern_type == "numeric_enum" and self._should_reject_temporal_numeric_candidate(filtered_items):
                    continue
                if pattern_type == "schema_row_enum" and self._looks_like_noise_schema_value_list(filtered_items):
                    continue
                if not self._looks_like_enum_section(
                    node,
                    normalized_text,
                    filtered_items,
                    pattern_type,
                    title_hint_override=title_hint_override,
                ):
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

        candidates.extend(self._detect_cross_node_schema_candidates(collection))

        combined_text = self.normalize_candidate_text("\n".join(node.text for node in collection.nodes))
        status_code_specs = self._detect_status_code_table_enums(combined_text, node=collection.nodes[0] if collection.nodes else None)
        for items, title_hint, candidate_text in status_code_specs:
            filtered_items = self._filter_items(items)
            if not filtered_items:
                continue
            representative_node = next(
                (
                    node
                    for node in collection.nodes
                    if "返回码" in node.text or "状态码含义" in node.text
                ),
                collection.nodes[0] if collection.nodes else None,
            )
            if representative_node is None:
                continue
            confidence = self._score_candidate(
                node=representative_node,
                items=filtered_items,
                pattern_type="numeric_enum",
            )
            if not self._passes_filters(filtered_items, confidence):
                continue
            if not self._looks_like_enum_section(
                representative_node,
                candidate_text,
                filtered_items,
                "numeric_enum",
                title_hint_override=title_hint,
            ):
                continue
            candidate = self._build_candidate(
                node=representative_node,
                normalized_text=candidate_text,
                pattern_type="numeric_enum",
                items=filtered_items,
                confidence=confidence,
                title_hint=title_hint,
            )
            candidates.append(candidate)

        candidates = self._dedupe_candidates(candidates)
        return self._prune_redundant_page_title_candidates(candidates)

    def save_candidates(self, candidates: List[EnumCandidate], path: str) -> None:
        """Save enum candidates to a JSON file for Stage 3 debugging."""
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [self._candidate_to_dict(candidate) for candidate in candidates]
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
