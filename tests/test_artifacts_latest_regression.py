"""Regression coverage for the `artifacts/latest/` default output layout."""

import asyncio
import json

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.extraction_models import EnumExtraction
from src.ingestion.clean_models import CleanedDocument, CleanedPage
from src.ingestion.document_models import Page, ParsedDocument
from src.ingestion.layout_models import LayoutBlock, LayoutBlockType, LayoutDocument, LayoutPage
from src.ingestion.node_models import NodeCollection, TextNode
from src.pipeline.run_workflow import main
from src.validation.validation_models import ValidatedEnum
from src.workflow.document_workflow import DocumentWorkflow
from src.workflow.workflow_config import WorkflowConfig


class FakeCleaner:
    def clean_document(self, document):
        return CleanedDocument(
            file_path=document.file_path,
            file_type=document.file_type,
            pages=[
                CleanedPage(
                    page_number=page.page_number,
                    raw_text=page.text,
                    cleaned_text=page.text,
                )
                for page in document.pages
            ],
        )


class FakeLayoutAnalyzer:
    def analyze_document(self, document):
        return LayoutDocument(
            file_path=document.file_path,
            file_type=document.file_type,
            pages=[
                LayoutPage(
                    page_number=page.page_number,
                    blocks=[
                        LayoutBlock(
                            block_type=LayoutBlockType.LIST,
                            text=page.cleaned_text,
                            page_number=page.page_number,
                            metadata={"block_id": f"page_{page.page_number}_block_0"},
                        )
                    ],
                )
                for page in document.pages
            ],
        )


class FakeSplitter:
    def split_document(self, document):
        return NodeCollection(
            nodes=[
                TextNode(
                    node_id="node_1",
                    text="风险等级：\n1：低危\n2：中危",
                    metadata={"block_type": "list", "title": "风险等级"},
                    file_path=document.file_path,
                    file_type=document.file_type,
                    page_number=1,
                    parent_id="risk_section",
                )
            ],
            file_path=document.file_path,
            file_type=document.file_type,
        )


class FakeDetector:
    def detect_collection(self, collection):
        return [
            EnumCandidate(
                candidate_id="candidate_1",
                node_id=collection.nodes[0].node_id,
                text=collection.nodes[0].text,
                pattern_type="numeric_enum",
                items=[EnumItem(key="1", value="低危"), EnumItem(key="2", value="中危")],
                page_number=1,
                file_path=collection.file_path,
                file_type=collection.file_type,
                parent_id="risk_section",
                title_hint="风险等级",
                confidence=0.88,
                metadata={"detector_version": "stage3_v1"},
            )
        ]

    def save_candidates(self, candidates, path):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([candidate.candidate_id for candidate in candidates], handle)


class FakeExtractor:
    def extract_collection(self, candidates):
        return [
            EnumExtraction(
                candidate_id=candidate.candidate_id,
                field="risk_level",
                mapping={"1": "低危", "2": "中危"},
                pattern_type=candidate.pattern_type,
                source_text=candidate.text,
                title_hint=candidate.title_hint,
                confidence=0.9,
                metadata={"prompt_version": "stage4_v1"},
            )
            for candidate in candidates
        ]

    def save_extractions(self, extractions, path):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([extraction.field for extraction in extractions], handle)


def fake_loader(_file_path: str) -> ParsedDocument:
    return ParsedDocument(
        file_path="/docs/spec.pdf",
        file_type="pdf",
        pages=[Page(page_number=1, text="风险等级：\n1：低危\n2：中危")],
    )


class TestArtifactsLatestRegression:
    """Regression tests for the default `artifacts/latest/` layout."""

    def test_workflow_config_defaults_point_to_artifacts_latest(self):
        config = WorkflowConfig()

        assert config.artifacts_dir == "artifacts/latest"
        assert config.output_path == "artifacts/latest/enum_results.json"

    def test_cli_uses_artifacts_latest_defaults(self, monkeypatch):
        captured = {}

        def fake_run_document_workflow(_file_path: str, *, config=None, **_kwargs):
            captured["config"] = config
            return [
                ValidatedEnum(
                    field="risk_level",
                    mapping={"1": "低危", "2": "中危"},
                    confidence=0.91,
                    candidate_id="candidate_1",
                    pattern_type="numeric_enum",
                    source_text="1：低危\n2：中危",
                )
            ]

        monkeypatch.setattr("src.pipeline.run_workflow.run_document_workflow", fake_run_document_workflow)

        exit_code = main(["/docs/spec.pdf"])
        config = captured["config"]

        assert exit_code == 0
        assert config.artifacts_dir == "artifacts/latest"
        assert config.output_path == "artifacts/latest/enum_results.json"

    def test_default_workflow_writes_artifacts_under_latest(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)

        workflow = DocumentWorkflow(
            config=WorkflowConfig(save_artifacts=True),
            loader=fake_loader,
            cleaner=FakeCleaner(),
            layout_analyzer=FakeLayoutAnalyzer(),
            splitter=FakeSplitter(),
            detector=FakeDetector(),
            extractor=FakeExtractor(),
        )

        async def run_workflow():
            return await workflow.run(file_path="/docs/spec.pdf")

        result = asyncio.run(run_workflow())

        assert result
        assert (tmp_path / "artifacts" / "latest" / "parsed.json").exists()
        assert (tmp_path / "artifacts" / "latest" / "validated.json").exists()
        assert (tmp_path / "artifacts" / "latest" / "enum_results.json").exists()
