"""RAG 管道中使用的文档节点模型。"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TextNode:
    """用于嵌入和检索的文本节点。"""

    node_id: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    # 来源信息
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    page_number: Optional[int] = None

    # 层级信息
    parent_id: Optional[str] = None
    child_ids: List[str] = field(default_factory=list)

    # 嵌入向量（后续设置）
    embedding: Optional[List[float]] = None


@dataclass
class NodeCollection:
    """文档节点的集合。"""

    nodes: List[TextNode]
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    total_nodes: int = 0
    total_chars: int = 0

    def __post_init__(self):
        if self.total_nodes == 0:
            self.total_nodes = len(self.nodes)
        if self.total_chars == 0:
            self.total_chars = sum(len(node.text) for node in self.nodes)
