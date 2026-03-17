"""文档结构识别的布局分析器。"""

import re
from typing import List

from .clean_models import CleanedDocument, CleanedPage
from .layout_models import LayoutBlock, LayoutBlockType, LayoutDocument, LayoutPage


class LayoutAnalyzer:
    """分析文档布局，识别结构元素。"""

    def __init__(self):
        self.title_patterns = [
            r"^[一二三四五六七八九十]+[、．.]",  # 中文序号
            r"^[（(][一二三四五六七八九十]+[)）]",  # 中文括号序号
            r"^第[一二三四五六七八九十\d]+[章节条款]",  # 第X章/节/条/款
            r"^Chapter\s+\d+",  # 英文章节
            r"^Section\s+\d+",  # 英文小节
            r"^\d+(?:\.\d+)+\s+\S",  # 1.1 概述
            r"^\d+\s+[^\s]",  # 1 概述
        ]
        self.list_item_patterns = [
            r"^\s*\d+[.:：、）)]\s*\S",
            r"^\s*[a-zA-Z][.:：、）)]\s+\S",
            r"^\s*[•·●▪\-–—]\s+\S",
        ]

    def _is_table_line(self, line: str) -> bool:
        """检测表格行。"""
        stripped = line.strip()
        return "|" in stripped and stripped.count("|") >= 2

    def _is_list_item(self, line: str) -> bool:
        """检测列表或枚举行。"""
        stripped = line.strip()
        if not stripped or self._is_table_line(stripped):
            return False

        return any(
            re.match(pattern, stripped, re.IGNORECASE)
            for pattern in self.list_item_patterns
        )

    def _is_title_line(self, line: str, all_lines: List[str], idx: int) -> bool:
        """检测标题行。"""
        stripped = line.strip()
        if not stripped or self._is_table_line(stripped) or self._is_list_item(stripped):
            return False

        for pattern in self.title_patterns:
            if re.match(pattern, stripped, re.IGNORECASE):
                return True

        if len(stripped) > 50:
            return False

        prev_blank = idx == 0 or not all_lines[idx - 1].strip()
        next_blank = idx == len(all_lines) - 1 or not all_lines[idx + 1].strip()
        return prev_blank and next_blank

    def _matches_title_pattern(self, line: str) -> bool:
        """只基于明确标题模式检测标题。"""
        stripped = line.strip()
        if not stripped:
            return False

        return any(
            re.match(pattern, stripped, re.IGNORECASE)
            for pattern in self.title_patterns
        )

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

        # 分类优先级: table -> list -> title -> paragraph
        if self._is_table_line(text):
            return LayoutBlockType.TABLE
        if self._is_list_item(text):
            return LayoutBlockType.LIST
        if self._matches_title_pattern(text):
            return LayoutBlockType.TITLE

        # 检查代码块
        if text.startswith("```") or re.match(r"^[>\s]*[{}\[\]()]", text):
            return LayoutBlockType.CODE

        # 检查引用
        if text.startswith(">") or text.startswith('"') or text.startswith('"'):
            return LayoutBlockType.QUOTE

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

        for line_index, line in enumerate(lines):
            if not line.strip():
                continue

            stripped = line.strip()
            if self._is_table_line(stripped):
                block_type = LayoutBlockType.TABLE
            elif self._is_list_item(stripped):
                block_type = LayoutBlockType.LIST
            elif self._is_title_line(stripped, lines, line_index):
                block_type = LayoutBlockType.TITLE
            else:
                block_type = self.detect_block_type(stripped)

            block = LayoutBlock(
                block_type=block_type,
                text=stripped,
                page_number=cleaned_page.page_number,
                metadata={
                    "block_id": f"page_{cleaned_page.page_number}_block_{len(blocks)}",
                    "line_index": line_index,
                },
            )
            blocks.append(block)

        return LayoutPage(
            page_number=cleaned_page.page_number,
            blocks=blocks
        )

    def analyze(self, document: CleanedDocument) -> LayoutDocument:
        """文档级分析别名，兼容 Stage 2 规划中的方法命名。"""
        return self.analyze_document(document)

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
