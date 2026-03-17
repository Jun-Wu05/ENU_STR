"""Workflow event models for the LlamaIndex document pipeline."""

from typing import List

from llama_index.core.workflow import Event, StartEvent

from ..detection.enum_models import EnumCandidate
from ..extraction.extraction_models import EnumExtraction
from ..ingestion.clean_models import CleanedDocument
from ..ingestion.document_models import ParsedDocument
from ..ingestion.layout_models import LayoutDocument
from ..ingestion.node_models import NodeCollection
from ..validation.validation_models import ValidatedEnum


class StartDocumentEvent(StartEvent):
    """Workflow start event that carries an input file path."""

    file_path: str


class ParsedDocumentEvent(Event):
    """Event emitted after Stage 1 parsing completes."""

    document: ParsedDocument


class CleanedDocumentEvent(Event):
    """Event emitted after Stage 2 cleaning completes."""

    document: CleanedDocument


class LayoutDocumentEvent(Event):
    """Event emitted after layout analysis completes."""

    document: LayoutDocument


class NodeCollectionEvent(Event):
    """Event emitted after structure splitting completes."""

    collection: NodeCollection


class EnumCandidatesEvent(Event):
    """Event emitted after enum candidate detection completes."""

    candidates: List[EnumCandidate]


class EnumExtractionsEvent(Event):
    """Event emitted after enum extraction completes."""

    extractions: List[EnumExtraction]


class ValidatedEnumsEvent(Event):
    """Event emitted after Stage 5 validation completes."""

    enums: List[ValidatedEnum]
