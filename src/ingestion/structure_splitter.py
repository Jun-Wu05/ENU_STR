"""将文档切分为结构化节点的分割器。"""

import hashlib
from typing import Dict, List, Optional

from .layout_models import LayoutBlockType, LayoutDocument, LayoutPage
from .node_models import NodeCollection, TextNode


class StructureSplitter:
    """基于结构将文档切分为节点。"""

    _SEMANTIC_TITLE_KEYWORDS = (
        "事件状态",
        "风险等级",
        "事件等级",
        "数据格式",
        "事件枚举表",
        "状态",
        "等级",
        "格式",
        "类型",
        "方式",
        "模式",
        "级别",
    )

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        min_chunk_size: int = 50
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def generate_node_id(self, text: str, page_number: int, index: int) -> str:
        """生成唯一的节点 ID。

        参数:
            text: 节点文本内容。
            page_number: 页码。
            index: 页内索引。

        返回:
            唯一的节点 ID 字符串。
        """
        content_hash = hashlib.md5(text.encode()).hexdigest()[:8]
        return f"node_{page_number}_{index}_{content_hash}"

    def _is_token_char(self, char: str) -> bool:
        """Return True when a character is part of an identifier-like token."""
        return char.isalnum() or char == "_"

    def _align_chunk_start(self, text: str, start: int, previous_start: int) -> int:
        """Avoid starting a chunk in the middle of an identifier-like token."""
        if start <= 0 or start >= len(text):
            return start

        aligned = start
        if self._is_token_char(text[aligned - 1]) and self._is_token_char(text[aligned]):
            while aligned > previous_start + 1 and self._is_token_char(text[aligned - 1]):
                aligned -= 1

        while aligned < len(text) and text[aligned] in " \t\r\n":
            aligned += 1

        return aligned

    def split_text(self, text: str) -> List[str]:
        """将文本切分为有重叠的块。

        参数:
            text: 待切分的文本。

        返回:
            文本块列表。
        """
        if len(text) <= self.chunk_size:
            return [text] if text.strip() else []

        chunks: List[str] = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size

            if end < len(text):
                # 尝试找到合适的断点
                break_point = text.rfind("\n", start, end)
                if break_point > start + self.min_chunk_size:
                    end = break_point
                else:
                    break_point = text.rfind(" ", start, end)
                    if break_point > start + self.min_chunk_size:
                        end = break_point

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end >= len(text):
                break

            raw_next_start = max(start + 1, end - self.chunk_overlap)
            next_start = self._align_chunk_start(text, raw_next_start, start)
            if next_start <= start:
                next_start = raw_next_start
            start = next_start

        return chunks

    def create_node(
        self,
        text: str,
        page_number: int,
        index: int,
        metadata: Optional[Dict[str, object]] = None,
        parent_id: Optional[str] = None,
    ) -> TextNode:
        """从文本创建文本节点。

        参数:
            text: 节点文本内容。
            page_number: 页码。
            index: 页内索引。
            metadata: 可选的元数据。

        返回:
            文本节点实例。
        """
        node_id = self.generate_node_id(text, page_number, index)

        return TextNode(
            node_id=node_id,
            text=text,
            page_number=page_number,
            metadata=metadata or {},
            parent_id=parent_id,
        )

    def _finalize_section(
        self,
        nodes: List[TextNode],
        page_number: int,
        node_index: int,
        section_lines: List[str],
        metadata: Dict[str, object],
    ) -> int:
        """将累积的章节内容稳定地切分为节点。"""
        section_text = "\n".join(line for line in section_lines if line.strip()).strip()
        if not section_text:
            return node_index

        parent_preview = (
            metadata.get("title")
            or metadata.get("first_block_text")
            or section_text[:50]
        )
        semantic_title = self._extract_semantic_title(parent_preview)
        parent_id = f"section_{page_number}_{hashlib.md5(parent_preview.encode()).hexdigest()[:8]}"
        chunks = self.split_text(section_text)

        for chunk_index, chunk in enumerate(chunks):
            chunk_metadata = dict(metadata)
            chunk_metadata["chunk_index"] = chunk_index
            chunk_metadata["chunk_count_hint"] = max(1, len(chunks))
            if semantic_title:
                chunk_metadata["semantic_title"] = semantic_title
            node = self.create_node(
                chunk,
                page_number,
                node_index,
                chunk_metadata,
                parent_id=parent_id,
            )
            nodes.append(node)
            node_index += 1

        return node_index

    def _extract_semantic_title(self, text: str) -> Optional[str]:
        """从混合标题中提取更干净的语义标题。"""
        stripped = text.strip()
        if not stripped:
            return None

        for keyword in self._SEMANTIC_TITLE_KEYWORDS:
            if keyword in stripped:
                return keyword

        return None

    def split_page(self, layout_page: LayoutPage) -> List[TextNode]:
        """将布局页面切分为节点。

        参数:
            layout_page: 待切分的布局页面对象。

        返回:
            文本节点列表。
        """
        nodes: List[TextNode] = []
        node_index = 0
        section_lines: List[str] = []
        current_metadata: Optional[Dict[str, object]] = None

        for block_index, block in enumerate(layout_page.blocks):
            if block.block_type == LayoutBlockType.TITLE:
                if section_lines and current_metadata is not None:
                    node_index = self._finalize_section(
                        nodes,
                        layout_page.page_number,
                        node_index,
                        section_lines,
                        current_metadata,
                    )
                section_lines = [block.text]
                current_metadata = {
                    "page_number": layout_page.page_number,
                    "section_start_block_index": block_index,
                    "title": block.text,
                    "block_type": LayoutBlockType.TITLE.value,
                    "block_types": [LayoutBlockType.TITLE.value],
                    "source_block_ids": [
                        block.metadata.get("block_id")
                        if block.metadata else None
                    ],
                    "first_block_text": block.text,
                }
            else:
                if current_metadata is None:
                    current_metadata = {
                        "page_number": layout_page.page_number,
                        "section_start_block_index": block_index,
                        "title": None,
                        "block_type": block.block_type.value,
                        "block_types": [],
                        "source_block_ids": [],
                        "first_block_text": block.text,
                    }
                section_lines.append(block.text)
                current_metadata["block_types"].append(block.block_type.value)
                current_metadata["source_block_ids"].append(
                    block.metadata.get("block_id") if block.metadata else None
                )

        if section_lines and current_metadata is not None:
            node_index = self._finalize_section(
                nodes,
                layout_page.page_number,
                node_index,
                section_lines,
                current_metadata,
            )

        return nodes

    def split_document(self, document: LayoutDocument) -> NodeCollection:
        """将整个文档切分为节点。

        参数:
            document: 待切分的布局文档对象。

        返回:
            包含所有节点的节点集合。
        """
        all_nodes: List[TextNode] = []

        for layout_page in document.pages:
            page_nodes = self.split_page(layout_page)
            all_nodes.extend(page_nodes)

        # 为所有节点添加来源元数据
        for node in all_nodes:
            node.file_path = document.file_path
            node.file_type = document.file_type

        return NodeCollection(
            nodes=all_nodes,
            file_path=document.file_path,
            file_type=document.file_type
        )
