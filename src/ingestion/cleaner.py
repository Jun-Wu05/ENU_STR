"""文档预处理的文本清洗器。

管道流程: merge_pages → remove_headers → remove_footers → normalize_line_breaks
→ remove_empty_lines → normalize_spaces → normalize_punctuation
→ merge_broken_lines → merge_enum_lines → remove_noise_symbols
"""

import re
from collections import Counter
from typing import List, Optional, Set

from .clean_models import CleanedDocument, CleanedPage, CleaningConfig
from .document_models import ParsedDocument


class TextCleaner:
    """清洗和规范化提取的文本内容。

    只执行文本层清洗，不做结构识别。
    """

    # PDF 提取常见的噪声符号
    NOISE_SYMBOLS = ["•", "▪", "·", "●", "○", "◦", "►", "▸", "", ""]
    PAGE_BREAK_TOKEN = "__CLEANER_PAGE_BREAK__"
    HEADER_SCAN_LINES = 3

    # 页脚模式
    FOOTER_PATTERNS = [
        r"^page\s*\d+",
        r"^page\s*\d+\s*/\s*\d+",
        r"^\d+\s*/\s*\d+$",
        r"^copyright\s*\d*",
        r"^©\s*\d*",
        r"^confidential",
        r"^-+$",
        r"^_+$",
    ]

    def __init__(self, config: Optional[CleaningConfig] = None):
        self.config = config or CleaningConfig()

    # ========== 规则 1: 合并页面 ==========
    def merge_pages(self, parsed_doc: ParsedDocument) -> str:
        """将所有页面合并为单个文档文本。

        参数:
            parsed_doc: 包含独立页面的解析文档。

        返回:
            包含页面分隔符的合并文本。
        """
        return f"\n{self.PAGE_BREAK_TOKEN}\n".join(
            page.text for page in parsed_doc.pages
        )

    # ========== 规则 2: 删除页眉 ==========
    def remove_page_headers(self, text: str, threshold: int = 2) -> str:
        """删除跨页重复的页眉行。

        参数:
            text: 文档文本。
            threshold: 视为页眉的最小出现次数。

        返回:
            删除页眉后的文本。
        """
        pages = self._split_merged_pages(text)
        if len(pages) < threshold:
            return text

        header_candidates = self._collect_repeated_header_candidates(pages, threshold)
        if not header_candidates:
            return text

        cleaned_pages = [
            self._remove_leading_header_lines(page_text, header_candidates)
            for page_text in pages
        ]
        return self._join_pages(cleaned_pages)

    # ========== 规则 3: 删除页脚 ==========
    def remove_page_footers(self, text: str) -> str:
        """删除页脚行，如 'Page 1 / 10'、'Copyright' 等。

        参数:
            text: 文档文本。

        返回:
            删除页脚后的文本。
        """
        lines = text.split("\n")
        cleaned_lines: List[str] = []

        for line in lines:
            stripped = line.strip().lower()
            is_footer = False
            for pattern in self.FOOTER_PATTERNS:
                if re.match(pattern, stripped, re.IGNORECASE):
                    is_footer = True
                    break
            if not is_footer:
                cleaned_lines.append(line)

        return "\n".join(cleaned_lines)

    # ========== 规则 4: 删除多余空行 ==========
    def remove_empty_lines(self, text: str) -> str:
        """删除空白行，并将连续空行效果压缩为单个换行。

        参数:
            text: 文档文本。

        返回:
            删除空白行后的文本，普通文本行之间仅保留单个换行符。
        """
        # 统一不同操作系统换行符
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        # 去掉仅包含空白字符的空行，并保留普通文本行
        lines: List[str] = [line for line in normalized.split("\n") if line.strip()]
        return "\n".join(lines)

    # ========== 规则 5: 空格标准化 ==========
    def normalize_spaces(self, text: str) -> str:
        """将多个空格标准化为单个空格。

        参数:
            text: 文档文本。

        返回:
            空格标准化后的文本。
        """
        # 只标准化水平空格，保留换行符
        result = []
        for line in text.split("\n"):
            normalized = re.sub(r"[ \t]+", " ", line)
            result.append(normalized)
        return "\n".join(result)

    # ========== 规则 6: 标点统一 ==========
    def normalize_punctuation(self, text: str) -> str:
        """统一标点符号（如 ':' 和 '：'）。

        参数:
            text: 文档文本。

        返回:
            标点统一后的文本。
        """
        # 统一冒号: ":" → "："
        text = text.replace(":", "：")
        # 统一其他常见标点
        text = text.replace(",", "，")
        text = text.replace(";", "；")
        text = re.sub(r"：\s+", "：", text)
        return text

    # ========== 规则 7: 合并断裂行 ==========
    def merge_broken_lines(self, text: str) -> str:
        """合并应该连接的短断裂行。

        参数:
            text: 文档文本。

        返回:
            合并断裂行后的文本。
        """
        lines = text.split("\n")
        result: List[str] = []
        i = 0

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # 跳过空行
            if not stripped:
                result.append(line)
                i += 1
                continue

            # 检查是否为短行且下一行不以指示符开头
            if len(stripped) < 10 and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                # 如果下一行看起来像新章节则不合并
                if next_line and not self._is_section_start(next_line):
                    merged = stripped + " " + next_line
                    result.append(merged)
                    i += 2
                    continue

            result.append(line)
            i += 1

        return "\n".join(result)

    def _is_section_start(self, line: str) -> bool:
        """检查行是否看起来像章节/标题开头。

        参数:
            line: 待检查的行。

        返回:
            如果行看起来是新章节开头则返回 True。
        """
        patterns = [
            r"^\d+[\.、．]",  # 1. 或 1、
            r"^[一二三四五六七八九十]+[、．.]",  # 一、
            r"^第[一二三四五六七八九十\d]+",  # 第X章
            r"^chapter\s",  # Chapter
            r"^#",  # Markdown 标题
            r"^(?:\d+\s*)?(?:事件状态|风险等级|事件等级|数据格式|事件枚举表|状态|等级|格式|类型|方式|模式|级别)\b",
        ]
        for pattern in patterns:
            if re.match(pattern, line, re.IGNORECASE):
                return True
        return False

    # ========== 规则 8: 合并枚举断裂行 ==========
    def merge_enum_lines(self, text: str) -> str:
        """修复断裂的枚举模式，如 '1：\n低危' → '1：低危'。

        参数:
            text: 文档文本。

        返回:
            修复枚举行后的文本。
        """
        lines = text.split("\n")
        result: List[str] = []
        i = 0

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # 检查行是否以枚举标记结尾
            if re.match(r"^\d+[：:]$", stripped):
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    # 与下一行合并
                    merged = stripped + next_line
                    result.append(merged)
                    i += 2
                    continue

            result.append(line)
            i += 1

        return "\n".join(result)

    # ========== 规则 9: 删除噪声符号 ==========
    def remove_noise_symbols(self, text: str) -> str:
        """删除 PDF 提取产生的噪声符号。

        参数:
            text: 文档文本。

        返回:
            删除噪声符号后的文本。
        """
        for symbol in self.NOISE_SYMBOLS:
            text = text.replace(symbol, "")
        # 同时删除行首的独立项目符号
        text = re.sub(r"^\s*[-–—]\s+", "", text, flags=re.MULTILINE)
        return text

    # ========== 规则 10: 换行标准化 ==========
    def normalize_line_breaks(self, text: str) -> str:
        """将所有换行符标准化为 \\n。

        参数:
            text: 文档文本。

        返回:
            换行标准化后的文本。
        """
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text

    # ========== 主管道 ==========
    def clean_document(self, document: ParsedDocument) -> CleanedDocument:
        """使用完整管道清洗文档中的所有页面。

        参数:
            document: 待清洗的解析文档。

        返回:
            应用了所有清洗规则的清洗文档对象。
        """
        merged_text = self.merge_pages(document)
        merged_text = self.remove_page_headers(merged_text)

        pages: List[CleanedPage] = []
        total_removed_chars = 0

        for original_page, page_text in zip(
            document.pages,
            self._split_merged_pages(merged_text),
        ):
            cleaned_text = self._clean_page_text(page_text)
            removed_chars = max(0, len(original_page.text) - len(cleaned_text))
            pages.append(
                CleanedPage(
                    page_number=original_page.page_number,
                    raw_text=original_page.text,
                    cleaned_text=cleaned_text,
                    removed_chars=removed_chars,
                )
            )
            total_removed_chars += removed_chars

        return CleanedDocument(
            file_path=document.file_path,
            file_type=document.file_type,
            pages=pages,
            total_removed_chars=total_removed_chars,
        )

    def _split_into_pages(self, text: str, original_page_count: int) -> List[CleanedPage]:
        """将清洗后的文本拆分回页面。

        参数:
            text: 清洗后的文本。
            original_page_count: 原始页数。

        返回:
            清洗页面对象列表。
        """
        # 按显式页面分隔符拆分
        sections = self._split_merged_pages(text)
        pages: List[CleanedPage] = []

        for i, section in enumerate(sections):
            if section.strip():
                pages.append(CleanedPage(
                    page_number=i + 1,
                    raw_text=section,
                    cleaned_text=section.strip(),
                    removed_chars=0
                ))

        # 确保至少有一个页面
        if not pages:
            pages.append(CleanedPage(
                page_number=1,
                raw_text=text,
                cleaned_text=text.strip(),
                removed_chars=0
            ))

        return pages

    def _clean_page_text(self, text: str) -> str:
        """对单页文本执行稳定的清洗管道。"""
        text = self.remove_page_footers(text)
        text = self.normalize_line_breaks(text)
        text = self.remove_empty_lines(text)
        text = self.normalize_spaces(text)
        text = self.normalize_punctuation(text)
        text = self.merge_broken_lines(text)
        text = self.merge_enum_lines(text)
        text = self.remove_noise_symbols(text)
        text = self.normalize_spaces(text)
        text = re.sub(r"：\s+", "：", text)
        return text.strip()

    def _split_merged_pages(self, text: str) -> List[str]:
        """按显式页分隔标记拆分合并文本。"""
        return text.split(f"\n{self.PAGE_BREAK_TOKEN}\n")

    def _join_pages(self, pages: List[str]) -> str:
        """按显式页分隔标记重新拼接页面文本。"""
        return f"\n{self.PAGE_BREAK_TOKEN}\n".join(pages)

    def _collect_repeated_header_candidates(
        self,
        pages: List[str],
        threshold: int,
    ) -> Set[str]:
        """收集跨页共享的连续页首前缀行作为页眉候选。"""
        page_openings = [
            self._extract_leading_nonempty_lines(page_text)
            for page_text in pages
        ]
        header_candidates: Set[str] = set()

        for index in range(self.HEADER_SCAN_LINES):
            positional_lines = [
                opening[index]
                for opening in page_openings
                if len(opening) > index and opening[index].strip()
            ]
            if len(positional_lines) < threshold:
                break

            counts = Counter(positional_lines)
            repeated_lines = [
                line for line, count in counts.items()
                if count >= threshold
            ]
            if not repeated_lines:
                break

            header_candidates.update(repeated_lines)

        return header_candidates

    def _extract_leading_nonempty_lines(self, text: str) -> List[str]:
        """提取页面开头附近的非空行，用于页眉候选判断。"""
        lines = self.normalize_line_breaks(text).split("\n")
        leading_lines: List[str] = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            leading_lines.append(stripped)
            if len(leading_lines) >= self.HEADER_SCAN_LINES:
                break

        return leading_lines

    def _remove_leading_header_lines(self, text: str, candidates: Set[str]) -> str:
        """只删除页面开头窗口内命中的重复页眉候选行。"""
        lines = self.normalize_line_breaks(text).split("\n")
        cleaned_lines: List[str] = []
        nonempty_seen = 0

        for line in lines:
            stripped = line.strip()
            if not stripped:
                cleaned_lines.append(line)
                continue

            if nonempty_seen < self.HEADER_SCAN_LINES and stripped in candidates:
                nonempty_seen += 1
                continue

            cleaned_lines.append(line)
            nonempty_seen += 1

        return "\n".join(cleaned_lines)

    def clean_page(self, raw_text: str, page_number: int) -> CleanedPage:
        """清洗单个页面（用于增量处理）。

        参数:
            raw_text: 页面原始文本。
            page_number: 页码。

        返回:
            包含清洗文本的清洗页面对象。
        """
        text = self.normalize_line_breaks(raw_text)
        text = self.remove_empty_lines(text)
        text = self.normalize_spaces(text)
        text = self.normalize_punctuation(text)
        text = self.remove_noise_symbols(text)
        text = self.normalize_spaces(text)
        text = re.sub(r"：\s+", "：", text)

        return CleanedPage(
            page_number=page_number,
            raw_text=raw_text,
            cleaned_text=text.strip(),
            removed_chars=len(raw_text) - len(text)
        )
