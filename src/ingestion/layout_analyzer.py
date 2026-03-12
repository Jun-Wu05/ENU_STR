"""文档结构识别的布局分析器。"""

import re
from typing import List, Optional

from .clean_models import CleanedDocument, CleanedPage
from .layout_models import BoundingBox, LayoutBlock, LayoutBlockType, LayoutDocument, LayoutPage


class LayoutAnalyzer:
    """分析文档布局，识别结构元素。"""

    def __init__(self):
        self.title_patterns = [
            r"^[一二三四五六七八九十]+[、．.]",  # 中文序号
            r"^[（(][一二三四五六七八九十]+[)）]",  # 中文括号序号
            r"^\d+[\.\、．]",  # 数字序号
            r"^第[一二三四五六七八九十\d]+[章节条款]",  # 第X章/节/条/款
            r"^Chapter\s+\d+",  # 英文章节
            r"^Section\s+\d+",  # 英文小节
        ]

    def detect_block_type(self, text: str) -> LayoutBlockType:
        """检测文本块的类型。

        参数:
            text: 待分析的文本内容。

        返回:
            检测到的布局块类型。
        """
        text = text.strip()

        if not text:
            return LayoutBlockType.UNKNOWN

        # 检查标题模式
        for pattern in self.title_patterns:
            if re.match(pattern, text, re.IGNORECASE):
                return LayoutBlockType.TITLE

        # 检查列表项
        if re.match(r"^[•·\-–—]\s", text):
            return LayoutBlockType.LIST
        if re.match(r"^\d+[）\)]\s", text):
            return LayoutBlockType.LIST

        # 检查代码块
        if text.startswith("```") or re.match(r"^[>\s]*[{}\[\]()]", text):
            return LayoutBlockType.CODE

        # 检查引用
        if text.startswith(">") or text.startswith('"') or text.startswith('"'):
            return LayoutBlockType.QUOTE

        # 检查表格（简单启发式）
        if "|" in text and text.count("|") >= 2:
            return LayoutBlockType.TABLE

        # 默认为段落
        return LayoutBlockType.PARAGRAPH

    def analyze_page(self, cleaned_page: CleanedPage) -> LayoutPage:
        """分析单页的布局。

        参数:
            cleaned_page: 清洗后的页面对象。

        返回:
            包含检测块的布局页面对象。
        """
        blocks: List[LayoutBlock] = []
        lines = cleaned_page.cleaned_text.split("\n")

        for line in lines:
            if not line.strip():
                continue

            block_type = self.detect_block_type(line)

            block = LayoutBlock(
                block_type=block_type,
                text=line.strip(),
                page_number=cleaned_page.page_number
            )
            blocks.append(block)

        return LayoutPage(
            page_number=cleaned_page.page_number,
            blocks=blocks
        )

    def analyze_document(self, document: CleanedDocument) -> LayoutDocument:
        """分析整个文档的布局。

        参数:
            document: 清洗后的文档对象。

        返回:
            包含所有页面分析结果的布局文档对象。
        """
        layout_pages: List[LayoutPage] = []

        for page in document.pages:
            layout_page = self.analyze_page(page)
            layout_pages.append(layout_page)

        return LayoutDocument(
            file_path=document.file_path,
            file_type=document.file_type,
            pages=layout_pages
        )
