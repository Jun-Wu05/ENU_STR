"""Baseline checks for the controlled DOCX enum sample."""

from pathlib import Path

import pytest
from docx import Document

from src.detection.enum_detector import EnumDetector
from src.ingestion.cleaner import TextCleaner
from src.ingestion.loader import load_document
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.structure_splitter import StructureSplitter


SIMPLE_ENUM_DOCX = Path("data") / "simple_enum_sample.docx"


@pytest.fixture(scope="module")
def simple_enum_candidate_haystacks():
    """Run the real pipeline once on the controlled DOCX sample."""
    assert SIMPLE_ENUM_DOCX.exists(), "Expected data/simple_enum_sample.docx to exist."

    document = load_document(str(SIMPLE_ENUM_DOCX))
    cleaned = TextCleaner().clean_document(document)
    layout = LayoutAnalyzer().analyze_document(cleaned)
    nodes = StructureSplitter().split_document(layout)
    candidates = EnumDetector().detect_collection(nodes)

    return {
        "document_text": document.pages[0].text,
        "candidate_texts": [
            f"{candidate.title_hint or ''} {candidate.text}".strip()
            for candidate in candidates
        ],
    }


@pytest.fixture(scope="module")
def simple_enum_docx_tables():
    """Inspect the raw DOCX table structure with python-docx."""
    assert SIMPLE_ENUM_DOCX.exists(), "Expected data/simple_enum_sample.docx to exist."

    document = Document(str(SIMPLE_ENUM_DOCX))
    tables = []
    for table in document.tables:
        tables.append([[cell.text for cell in row.cells] for row in table.rows])
    return tables


class TestSimpleEnumSample:
    """Regression checks for the smallest useful enum sample."""

    def test_docx_sample_contains_the_three_core_enum_topics(self, simple_enum_candidate_haystacks):
        document_text = simple_enum_candidate_haystacks["document_text"]

        assert "1 事件状态" in document_text
        assert "2 数据格式" in document_text
        assert "3 事件枚举表" in document_text
        assert "4 风险等级" in document_text
        assert "1：有风险" in document_text
        assert "1：JSON" in document_text
        assert "1：低危" in document_text

    def test_pipeline_keeps_the_core_enum_content_without_noise(self, simple_enum_candidate_haystacks):
        candidate_texts = simple_enum_candidate_haystacks["candidate_texts"]
        joined = "\n".join(candidate_texts).lower()

        assert len(candidate_texts) >= 5
        assert any("事件状态" in text for text in candidate_texts)
        assert any("数据格式" in text for text in candidate_texts)
        assert any("风险等级" in text for text in candidate_texts)
        assert any("event_level" in text for text in candidate_texts)
        assert any("event_state" in text for text in candidate_texts)
        assert "version" not in joined
        assert "date" not in joined
        assert "schema" not in joined

    def test_docx_table_is_present_and_readable(self, simple_enum_docx_tables, simple_enum_candidate_haystacks):
        document_text = simple_enum_candidate_haystacks["document_text"]

        assert len(simple_enum_docx_tables) == 1
        assert simple_enum_docx_tables[0][0] == ["字段名", "类型", "说明", "示例"]
        assert simple_enum_docx_tables[0][1] == [
            "event_level",
            "string",
            "事件等级",
            "nil / low / medium / high / critical",
        ]
        assert simple_enum_docx_tables[0][2] == [
            "event_state",
            "string",
            "事件状态",
            "risky / ignored / processed",
        ]
        assert "event_level" in document_text
        assert "event_state" in document_text
        assert "nil / low / medium / high / critical" in document_text
        assert "risky / ignored / processed" in document_text
