"""Unit tests for TextCleaner.remove_empty_lines."""

from src.ingestion.cleaner import TextCleaner


class TestRemoveEmptyLines:
    """Tests that only target remove_empty_lines behavior."""

    def test_compress_multiple_consecutive_empty_lines(self):
        """连续多个空行应被压缩，只保留文本行之间一个换行。"""
        cleaner = TextCleaner()
        text = "line1\n\n\n\nline2"

        result = cleaner.remove_empty_lines(text)

        assert result == "line1\nline2"

    def test_whitespace_only_lines_are_treated_as_empty(self):
        """只有空格或制表符的行应视为空行并被移除。"""
        cleaner = TextCleaner()
        text = "line1\n   \n\t\t\nline2"

        result = cleaner.remove_empty_lines(text)

        assert result == "line1\nline2"

    def test_single_line_text_stays_unchanged(self):
        """普通单行文本应保持不变。"""
        cleaner = TextCleaner()
        text = "just one line"

        result = cleaner.remove_empty_lines(text)

        assert result == "just one line"

    def test_leading_and_trailing_empty_lines(self):
        """前后空行应被正确移除。"""
        cleaner = TextCleaner()
        text = "\n\nheader\nbody\n\n\n"

        result = cleaner.remove_empty_lines(text)

        assert result == "header\nbody"

    def test_mixed_text_and_empty_lines(self):
        """混合文本与空行时应只保留有效文本行顺序。"""
        cleaner = TextCleaner()
        text = "a\n\nb\n   \n\nc\n\n\nd"

        result = cleaner.remove_empty_lines(text)

        assert result == "a\nb\nc\nd"
