"""文档处理的数据接入模块。"""

from .clean_models import CleanedDocument, CleanedPage, CleaningConfig
from .cleaner import TextCleaner
from .document_models import CleanDocument, Page, ParsedDocument, UnsupportedFileTypeError
from .layout_analyzer import LayoutAnalyzer
from .layout_models import BoundingBox, LayoutBlock, LayoutBlockType, LayoutDocument, LayoutPage
from .loader import load_document
from .node_models import NodeCollection, TextNode
from .parser_docx import parse_docx
from .parser_pdf import parse_pdf
from .structure_splitter import StructureSplitter

__all__ = [
    # 文档模型
    "Page",
    "ParsedDocument",
    "CleanDocument",
    # 清洗
    "CleanedPage",
    "CleanedDocument",
    "CleaningConfig",
    "TextCleaner",
    # 布局
    "LayoutBlockType",
    "BoundingBox",
    "LayoutBlock",
    "LayoutPage",
    "LayoutDocument",
    "LayoutAnalyzer",
    # 节点
    "TextNode",
    "NodeCollection",
    "StructureSplitter",
    # 解析器
    "parse_pdf",
    "parse_docx",
    "load_document",
    # 异常
    "UnsupportedFileTypeError",
]
