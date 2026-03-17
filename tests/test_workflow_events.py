"""Tests for workflow event models."""

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.extraction_models import EnumExtraction
from src.ingestion.clean_models import CleanedDocument, CleanedPage
from src.ingestion.document_models import Page, ParsedDocument
from src.ingestion.layout_models import LayoutBlock, LayoutBlockType, LayoutDocument, LayoutPage
from src.ingestion.node_models import NodeCollection, TextNode
from src.validation.validation_models import ValidatedEnum
from src.workflow.workflow_events import (
    CleanedDocumentEvent,
    EnumCandidatesEvent,
    EnumExtractionsEvent,
    LayoutDocumentEvent,
    NodeCollectionEvent,
    ParsedDocumentEvent,
    StartDocumentEvent,
    ValidatedEnumsEvent,
)


class TestWorkflowEvents:
    """Tests for basic workflow event construction."""

    def test_start_document_event_preserves_file_path(self):
        event = StartDocumentEvent(file_path="/docs/spec.pdf")

        assert event.file_path == "/docs/spec.pdf"

    def test_stage_events_preserve_payload_fields(self):
        parsed = ParsedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[Page(page_number=1, text="raw text")],
        )
        cleaned = CleanedDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[CleanedPage(page_number=1, raw_text="raw", cleaned_text="clean")],
        )
        layout = LayoutDocument(
            file_path="/docs/spec.pdf",
            file_type="pdf",
            pages=[
                LayoutPage(
                    page_number=1,
                    blocks=[LayoutBlock(block_type=LayoutBlockType.PARAGRAPH, text="clean", page_number=1)],
                )
            ],
        )
        nodes = NodeCollection(
            nodes=[TextNode(node_id="node_1", text="clean", page_number=1)],
            file_path="/docs/spec.pdf",
            file_type="pdf",
        )
        candidates = [
            EnumCandidate(
                candidate_id="candidate_1",
                node_id="node_1",
                text="1：低危\n2：中危",
                pattern_type="numeric_enum",
                items=[EnumItem(key="1", value="低危"), EnumItem(key="2", value="中危")],
            )
        ]
        extractions = [
            EnumExtraction(
                candidate_id="candidate_1",
                field="risk_level",
                mapping={"1": "低危", "2": "中危"},
                pattern_type="numeric_enum",
                source_text="1：低危\n2：中危",
            )
        ]
        validated = [
            ValidatedEnum(
                field="risk_level",
                mapping={"1": "低危", "2": "中危"},
                confidence=0.91,
                candidate_id="candidate_1",
                pattern_type="numeric_enum",
                source_text="1：低危\n2：中危",
            )
        ]

        assert ParsedDocumentEvent(document=parsed).document == parsed
        assert CleanedDocumentEvent(document=cleaned).document == cleaned
        assert LayoutDocumentEvent(document=layout).document == layout
        assert NodeCollectionEvent(collection=nodes).collection == nodes
        assert EnumCandidatesEvent(candidates=candidates).candidates == candidates
        assert EnumExtractionsEvent(extractions=extractions).extractions == extractions
        assert ValidatedEnumsEvent(enums=validated).enums == validated
