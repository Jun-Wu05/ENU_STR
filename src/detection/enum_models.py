"""Data models for Stage 3 enum candidate detection."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class EnumItem:
    """A single detected enum key-value pair."""

    key: str
    value: str


@dataclass
class EnumCandidate:
    """A structured enum detection candidate produced from a Stage 2 node."""

    candidate_id: str
    node_id: str
    text: str
    pattern_type: str
    items: List[EnumItem]
    page_number: Optional[int] = None
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    parent_id: Optional[str] = None
    title_hint: Optional[str] = None
    confidence: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DetectionConfig:
    """Minimal configuration for enum candidate detection."""

    min_item_count: int = 2
    min_confidence: float = 0.0
    min_enum_line_ratio: float = 0.15
    short_list_min_length: int = 3
    short_list_max_item_length: int = 12
    max_item_value_length: int = 24
    max_title_hint_length: int = 32
    detector_version: str = "stage3_v1"
