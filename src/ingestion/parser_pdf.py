"""使用 LlamaIndex 实现 PDF 解析器。"""

from llama_index.core import SimpleDirectoryReader

from .document_models import Page, ParsedDocument


def parse_pdf(file_path: str) -> ParsedDocument:
    """使用 LlamaIndex 解析 PDF 文件并提取文本内容。

    参数:
        file_path: 待解析的 PDF 文件路径。

    返回:
        包含所有页面提取文本的解析文档对象。

    异常:
        RuntimeError: PDF 文件无法打开时抛出。
    """
    try:
        reader = SimpleDirectoryReader(input_files=[file_path])
        documents = reader.load_data()
    except Exception as e:
        raise RuntimeError(f"无法打开 PDF 文件: {file_path}") from e

    pages = []
    for page_number, doc in enumerate(documents, start=1):
        text = doc.text if doc.text else ""

        page_obj = Page(
            page_number=page_number,
            text=text
        )
        pages.append(page_obj)

    return ParsedDocument(
        file_path=file_path,
        file_type="pdf",
        pages=pages
    )
