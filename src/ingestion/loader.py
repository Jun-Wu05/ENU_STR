"""根据文件类型路由到相应解析器的文档加载器。"""

from pathlib import Path

from .document_models import ParsedDocument, UnsupportedFileTypeError
from .parser_docx import parse_docx
from .parser_pdf import parse_pdf


def load_document(file_path: str) -> ParsedDocument:
    """根据文件扩展名加载并解析文档。

    参数:
        file_path: 待加载的文档文件路径。

    返回:
        包含提取内容的解析文档对象。

    异常:
        UnsupportedFileTypeError: 文件类型不支持时抛出。
    """
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        return parse_pdf(file_path)
    elif extension == ".docx":
        return parse_docx(file_path)
    else:
        raise UnsupportedFileTypeError(extension)
