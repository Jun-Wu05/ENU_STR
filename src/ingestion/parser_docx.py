"""使用 LlamaIndex 实现 DOCX 解析器。"""

from llama_index.core import SimpleDirectoryReader
from llama_index.readers.file import DocxReader

from .document_models import Page, ParsedDocument


def parse_docx(file_path: str) -> ParsedDocument:
    """使用 LlamaIndex 解析 DOCX 文件并提取文本内容。

    参数:
        file_path: 待解析的 DOCX 文件路径。

    返回:
        包含提取文本（作为单页）的解析文档对象。

    异常:
        RuntimeError: DOCX 文件无法打开时抛出。
    """
    try:
        reader = DocxReader()
        documents = reader.load_data(file_path)
    except Exception as e:
        raise RuntimeError(f"无法打开 DOCX 文件: {file_path}") from e

    full_text = "\n".join(doc.text for doc in documents if doc.text)

    page = Page(
        page_number=1,
        text=full_text
    )

    return ParsedDocument(
        file_path=file_path,
        file_type="docx",
        pages=[page]
    )
