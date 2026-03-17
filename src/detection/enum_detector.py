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

    def __init__(self, config: Optional[DetectionConfig] = None):
        """Initialize the detector with minimal runtime configuration."""
        self.config = config or DetectionConfig()
        self.numeric_pattern = re.compile(
            r"^\s*(\d+)\s*[：:、\.．]\s*(.+?)\s*$",
            re.MULTILINE,
        )
        self.numeric_inline_pattern = re.compile(
            r"(\d+)\s*[：:、\.．]\s*([^\n]+?)(?=(?:\s+\d+\s*[：:、\.．])|$)"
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

    def _detect_numeric_enum(self, text: str) -> Optional[List[EnumItem]]:
        """Detect numeric enum items from normalized multi-line text."""
        items: List[EnumItem] = []

        for line in text.split("\n"):
            stripped_line = line.strip()
            if not stripped_line:
                continue

            inline_matches = self.numeric_inline_pattern.findall(stripped_line)
            if inline_matches:
                items.extend(
                    EnumItem(key=key.strip(), value=value.strip())
                    for key, value in inline_matches
                    if key.strip() and value.strip()
                )
                continue

            line_match = self.numeric_pattern.match(stripped_line)
            if line_match:
                key, value = line_match.groups()
                if key.strip() and value.strip():
                    items.append(EnumItem(key=key.strip(), value=value.strip()))

        if len(items) < self.config.min_item_count:
            return None
        return items

    def _detect_keyvalue_enum(self, text: str) -> Optional[List[EnumItem]]:
        """Detect key-value enum items from normalized multi-line text."""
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
            return None

        lines = [line.strip() for line in text.split("\n") if line.strip()]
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
        ):
            return first_line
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
    ) -> EnumCandidate:
        """Build an enum candidate from a matched node."""
        candidate_source = f"{node.node_id}:{pattern_type}:{normalized_text}"
        candidate_id = hashlib.md5(candidate_source.encode("utf-8")).hexdigest()[:12]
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
    ) -> Optional[Tuple[str, List[EnumItem]]]:
        """Try the currently supported detection rules in order."""
        numeric_items = self._detect_numeric_enum(normalized_text)
        if numeric_items is not None:
            return ("numeric_enum", numeric_items)

        keyvalue_items = self._detect_keyvalue_enum(normalized_text)
        if keyvalue_items is not None:
            return ("keyvalue_enum", keyvalue_items)

        table_items = self._detect_table_enum(normalized_text, node=node)
        if table_items is not None:
            return ("table_enum", table_items)

        short_list_items = self._detect_short_list_enum(normalized_text, node=node)
        if short_list_items is not None:
            return ("short_list_enum", short_list_items)

        return None

    def detect_node(self, node: TextNode) -> Optional[EnumCandidate]:
        """Inspect a single node and return an enum candidate when rules match."""
        normalized_text = self.normalize_candidate_text(node.text)
        if not normalized_text:
            return None

        match = self._match_candidate(node, normalized_text)
        if match is None:
            return None

        pattern_type, items = match
        items = self._filter_items(items)
        title_hint = self._extract_title_hint(node)
        confidence = self._score_candidate(
            node=node,
            items=items,
            pattern_type=pattern_type,
        )
        if not self._passes_filters(items, confidence):
            return None

        candidate = self._build_candidate(
            node=node,
            normalized_text=normalized_text,
            pattern_type=pattern_type,
            items=items,
            confidence=confidence,
        )
        candidate.title_hint = title_hint
        return candidate

    def detect_collection(self, collection: NodeCollection) -> List[EnumCandidate]:
        """Inspect a node collection and gather all non-empty enum candidates."""
        candidates: List[EnumCandidate] = []

        for node in collection.nodes:
            candidate = self.detect_node(node)
            if candidate is not None:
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
