"""文档清洗阶段的数据模型。"""

from datetime import datetime
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class CleanedPage:
    """清洗后的单页数据。"""

    page_number: int
    raw_text: str
    cleaned_text: str
    removed_chars: int = 0


@dataclass
class CleanedDocument:
    """清洗后的完整文档。"""

    file_path: str
    file_type: str
    pages: List[CleanedPage]
    total_removed_chars: int = 0
    cleaning_stats: Dict[str, int] = field(default_factory=dict)
    cleaning_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def __post_init__(self):
        """自动计算总移除字符数。"""
        if not self.total_removed_chars:
            self.total_removed_chars = sum(p.removed_chars for p in self.pages)


@dataclass
class CleaningConfig:
    """文本清洗配置项。"""

    normalize_whitespace: bool = True
    remove_extra_newlines: bool = True
    strip_whitespace: bool = True
    remove_empty_lines: bool = True
    min_line_length: int = 0
