"""文档模型定义。"""

from dataclasses import dataclass
from typing import List


class UnsupportedFileTypeError(Exception):
    """不支持的文件类型异常。"""

    def __init__(self, file_type: str):
        self.file_type = file_type
        super().__init__(f"不支持的文件类型: {file_type}")


@dataclass
class Page:
    """文档中的单页数据。"""

    page_number: int
    text: str


@dataclass
class ParsedDocument:
    """解析后的文档，包含元数据和提取的页面。"""

    file_path: str
    file_type: str
    pages: List[Page]


@dataclass
class CleanDocument:
    """数据清洗后的文档。

    这是数据清洗层的输出，包含标准化和清洗后的文本内容。
    """

    file_path: str
    file_type: str
    pages: List[Page]
    cleaned_at: str  # ISO 格式时间戳
