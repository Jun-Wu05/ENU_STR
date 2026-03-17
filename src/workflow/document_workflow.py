"""LlamaIndex Workflow orchestration for the document extraction pipeline."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from llama_index.core.workflow import StopEvent, Workflow, step

from ..detection.enum_detector import EnumDetector
from ..detection.enum_models import EnumCandidate
from ..extraction.enum_extractor import EnumExtractor
from ..extraction.extraction_models import EnumExtraction
from ..ingestion.clean_models import CleanedDocument
from ..ingestion.cleaner import TextCleaner
from ..ingestion.document_models import ParsedDocument
from ..ingestion.layout_analyzer import LayoutAnalyzer
from ..ingestion.layout_models import LayoutBlock, LayoutDocument
from ..ingestion.loader import load_document
from ..ingestion.node_models import NodeCollection
from ..ingestion.structure_splitter import StructureSplitter
from ..output.json_writer import JsonWriter
from ..validation.enum_validator import EnumValidator
from ..validation.validation_models import ValidatedEnum
from .workflow_config import WorkflowConfig
from .workflow_events import (
    CleanedDocumentEvent,
    EnumCandidatesEvent,
    EnumExtractionsEvent,
    LayoutDocumentEvent,
    NodeCollectionEvent,
    ParsedDocumentEvent,
    StartDocumentEvent,
    ValidatedEnumsEvent,
)


class DocumentWorkflow(Workflow):
    """Workflow that orchestrates the existing Stage 1-4 pipeline."""

    def __init__(
        self,
        config: Optional[WorkflowConfig] = None,
        loader=load_document,
        cleaner: Optional[TextCleaner] = None,
        layout_analyzer: Optional[LayoutAnalyzer] = None,
        splitter: Optional[StructureSplitter] = None,
        detector: Optional[EnumDetector] = None,
        extractor: Optional[EnumExtractor] = None,
        validator: Optional[EnumValidator] = None,
        writer: Optional[JsonWriter] = None,
        **workflow_kwargs: Any,
    ) -> None:
        self.config = config or WorkflowConfig()
        timeout = workflow_kwargs.pop("timeout", self.config.workflow_timeout)
        super().__init__(timeout=timeout, **workflow_kwargs)
        self.loader = loader
        self.cleaner = cleaner or TextCleaner()
        self.layout_analyzer = layout_analyzer or LayoutAnalyzer()
        self.splitter = splitter or StructureSplitter()
        self.detector = detector or EnumDetector()
        self.extractor = extractor or EnumExtractor(
            config=self.config.to_extraction_config()
        )
        self.validator = validator or EnumValidator(
            min_mapping_size=self.config.min_mapping_size
        )
        self.writer = writer or JsonWriter(output_path=self.config.output_path)

    def _artifact_path(self, filename: str) -> Path:
        return Path(self.config.artifacts_dir) / filename

    def _write_json_artifact(self, filename: str, payload: Dict[str, Any]) -> None:
        if not self.config.save_artifacts:
            return

        output_path = self._artifact_path(filename)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _parsed_to_dict(self, document: ParsedDocument) -> Dict[str, Any]:
        return {
            "file_path": document.file_path,
            "file_type": document.file_type,
            "pages": [
                {
                    "page_number": page.page_number,
                    "text": page.text,
                }
                for page in document.pages
            ],
        }

    def _cleaned_to_dict(self, document: CleanedDocument) -> Dict[str, Any]:
        return {
            "file_path": document.file_path,
            "file_type": document.file_type,
            "total_removed_chars": document.total_removed_chars,
            "cleaning_stats": document.cleaning_stats,
            "cleaning_timestamp": document.cleaning_timestamp,
            "pages": [
                {
                    "page_number": page.page_number,
                    "raw_text": page.raw_text,
                    "cleaned_text": page.cleaned_text,
                    "removed_chars": page.removed_chars,
                }
                for page in document.pages
            ],
        }

    def _layout_block_to_dict(self, block: LayoutBlock) -> Dict[str, Any]:
        return {
            "block_type": block.block_type.value,
            "text": block.text,
            "page_number": block.page_number,
            "confidence": block.confidence,
            "metadata": block.metadata,
            "bbox": (
                None
                if block.bbox is None
                else {
                    "x": block.bbox.x,
                    "y": block.bbox.y,
                    "width": block.bbox.width,
                    "height": block.bbox.height,
                }
            ),
        }

    def _layout_to_dict(self, document: LayoutDocument) -> Dict[str, Any]:
        return {
            "file_path": document.file_path,
            "file_type": document.file_type,
            "pages": [
                {
                    "page_number": page.page_number,
                    "width": page.width,
                    "height": page.height,
                    "blocks": [
                        self._layout_block_to_dict(block) for block in page.blocks
                    ],
                }
                for page in document.pages
            ],
        }

    def _nodes_to_dict(self, collection: NodeCollection) -> Dict[str, Any]:
        return {
            "file_path": collection.file_path,
            "file_type": collection.file_type,
            "total_nodes": collection.total_nodes,
            "total_chars": collection.total_chars,
            "nodes": [
                {
                    "node_id": node.node_id,
                    "text": node.text,
                    "metadata": node.metadata,
                    "file_path": node.file_path,
                    "file_type": node.file_type,
                    "page_number": node.page_number,
                    "parent_id": node.parent_id,
                    "child_ids": node.child_ids,
                }
                for node in collection.nodes
            ],
        }

    def _save_candidates(self, candidates: List[EnumCandidate]) -> None:
        if not self.config.save_artifacts:
            return
        self.detector.save_candidates(
            candidates, str(self._artifact_path("enum_candidates.json"))
        )

    def _save_extractions(self, extractions: List[EnumExtraction]) -> None:
        if not self.config.save_artifacts:
            return
        self.extractor.save_extractions(
            extractions, str(self._artifact_path("enum_extractions.json"))
        )

    def _validated_to_dict(self, enums: List[ValidatedEnum]) -> Dict[str, Any]:
        return {
            "count": len(enums),
            "items": [enum.model_dump() for enum in enums],
        }

    def _save_validated(self, enums: List[ValidatedEnum]) -> None:
        if not self.config.save_artifacts:
            return
        self._write_json_artifact(
            "validated.json",
            self._validated_to_dict(enums),
        )

    @step
    async def parse_document(self, ev: StartDocumentEvent) -> ParsedDocumentEvent:
        """Run Stage 1 document parsing."""
        document = self.loader(ev.file_path)
        self._write_json_artifact("parsed.json", self._parsed_to_dict(document))
        return ParsedDocumentEvent(document=document)

    @step
    async def clean_document(self, ev: ParsedDocumentEvent) -> CleanedDocumentEvent:
        """Run Stage 2 text cleaning."""
        document = self.cleaner.clean_document(ev.document)
        self._write_json_artifact("cleaned.json", self._cleaned_to_dict(document))
        return CleanedDocumentEvent(document=document)

    @step
    async def analyze_layout(self, ev: CleanedDocumentEvent) -> LayoutDocumentEvent:
        """Run Stage 2 layout analysis."""
        document = self.layout_analyzer.analyze_document(ev.document)
        self._write_json_artifact("layout.json", self._layout_to_dict(document))
        return LayoutDocumentEvent(document=document)

    @step
    async def split_structure(self, ev: LayoutDocumentEvent) -> NodeCollectionEvent:
        """Run Stage 2 structure splitting."""
        collection = self.splitter.split_document(ev.document)
        self._write_json_artifact("nodes.json", self._nodes_to_dict(collection))
        return NodeCollectionEvent(collection=collection)

    @step
    async def detect_candidates(self, ev: NodeCollectionEvent) -> EnumCandidatesEvent:
        """Run Stage 3 enum candidate detection."""
        candidates = self.detector.detect_collection(ev.collection)
        self._save_candidates(candidates)
        return EnumCandidatesEvent(candidates=candidates)

    @step
    async def extract_enums(self, ev: EnumCandidatesEvent) -> EnumExtractionsEvent:
        """Run Stage 4 enum extraction."""
        if not self.config.enable_extraction:
            extractions: List[EnumExtraction] = []
        else:
            extractions = self.extractor.extract_collection(ev.candidates)
        self._save_extractions(extractions)
        return EnumExtractionsEvent(extractions=extractions)

    @step
    async def validate_enums(self, ev: EnumExtractionsEvent) -> ValidatedEnumsEvent:
        """Run Stage 5 validation."""
        enums = self.validator.validate_collection(ev.extractions)
        self._save_validated(enums)
        return ValidatedEnumsEvent(enums=enums)

    @step
    async def write_results(self, ev: ValidatedEnumsEvent) -> StopEvent:
        """Run Stage 6 JSON writing and finish the workflow."""
        self.writer.write(ev.enums, self.config.output_path)
        return StopEvent(result=ev.enums)
