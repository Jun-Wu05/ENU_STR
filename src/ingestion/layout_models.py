"""文档布局分析的数据模型。"""

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class LayoutBlockType(Enum):
    """文档布局块的类型。"""

    TITLE = "title"
    PARAGRAPH = "paragraph"
    LIST = "list"
    TABLE = "table"
    HEADER = "header"
    FOOTER = "footer"
    FOOTNOTE = "footnote"
    CODE = "code"
    QUOTE = "quote"
    IMAGE = "image"
    UNKNOWN = "unknown"


@dataclass
class BoundingBox:
    """布局元素的边界框。"""

    x: float
    y: float
    width: float
    height: float


@dataclass
class LayoutBlock:
    """文档中的单个布局块。"""

    block_type: LayoutBlockType
    text: str
    bbox: Optional[BoundingBox] = None
    page_number: int = 1
    confidence: float = 1.0
    metadata: dict = None


@dataclass
class LayoutPage:
    """单页的布局分析结果。"""

    page_number: int
    blocks: List[LayoutBlock]
    width: Optional[float] = None
    height: Optional[float] = None


@dataclass
class LayoutDocument:
    """整个文档的布局分析结果。"""

    file_path: str
    file_type: str
    pages: List[LayoutPage]
