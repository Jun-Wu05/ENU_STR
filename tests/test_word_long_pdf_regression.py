"""Regression coverage for the noisy `data/word_long.pdf` document."""

from pathlib import Path

import pytest

from src.detection.enum_detector import EnumDetector
from src.ingestion.cleaner import TextCleaner
from src.ingestion.loader import load_document
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.structure_splitter import StructureSplitter


WORD_LONG_PDF = Path("data") / "word_long.pdf"


@pytest.fixture(scope="module")
def word_long_candidate_haystacks():
    """Run the real Stage 1-3 pipeline once for the long sample PDF."""
    assert WORD_LONG_PDF.exists(), "Expected data/word_long.pdf to exist."

    document = load_document(str(WORD_LONG_PDF))
    cleaned = TextCleaner().clean_document(document)
    layout = LayoutAnalyzer().analyze_document(cleaned)
    nodes = StructureSplitter().split_document(layout)
    candidates = EnumDetector().detect_collection(nodes)

    return [
        f"{candidate.title_hint or ''} {candidate.text}".strip()
        for candidate in candidates
    ]


class TestWordLongPdfRegression:
    """Regression checks for false positives on the long Word sample."""

    def test_keeps_true_enum_topics(self, word_long_candidate_haystacks):
        haystacks = word_long_candidate_haystacks

        assert any("事件状态" in item for item in haystacks)
        assert any("数据格式" in item for item in haystacks)
        assert any("风险等级" in item for item in haystacks)

    def test_keeps_flattened_schema_row_enums(self, word_long_candidate_haystacks):
        haystacks = [item.lower() for item in word_long_candidate_haystacks]

        assert any(
            "event_level" in item
            and "nil / low / medium / high / critical" in item
            for item in haystacks
        )
        assert any(
            "event_state" in item
            and "risky / ignored / processed" in item
            for item in haystacks
        )

    def test_filters_obvious_false_positive_topics(self, word_long_candidate_haystacks):
        haystacks = [item.lower() for item in word_long_candidate_haystacks]
        bad_markers = [
            "vuln_publish_date",
            "vuln_modify_date",
            "vuln_affected_versions",
            "schema",
            "version",
            "date",
            "代码表",
            "字段说明",
        ]

        assert not any(
            marker in haystack
            for haystack in haystacks
            for marker in bad_markers
        )
