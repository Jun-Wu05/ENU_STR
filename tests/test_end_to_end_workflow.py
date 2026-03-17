"""End-to-end workflow tests."""

import json

from src.ingestion.document_models import Page, ParsedDocument

from src.extraction.enum_extractor import EnumExtractor
from src.validation.validation_models import ValidatedEnum
from src.workflow.document_workflow import DocumentWorkflow
from src.workflow.workflow_config import WorkflowConfig


class FakeClient:
    """Simple fake Stage 4 client that returns deterministic JSON."""

    def __call__(self, prompt: str):
        if "风险等级" in prompt:
            return {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}
        return {"text": '{"field":"unknown_field","mapping":{"1":"A","2":"B"}}'}


class TestEndToEndWorkflow:
    """Lightweight end-to-end tests for the workflow stack."""

    def test_real_stage2_to_stage6_components_with_fake_loader_and_client(self, tmp_path):
        artifact_dir = tmp_path / "artifacts"
        output_path = tmp_path / "enum_results.json"

        def fake_loader(_file_path: str) -> ParsedDocument:
            return ParsedDocument(
                file_path="/docs/spec.pdf",
                file_type="pdf",
                pages=[
                    Page(page_number=1, text="风险等级：\n1：低危\n2：中危"),
                    Page(page_number=2, text="普通说明段落\n这里没有枚举内容"),
                ],
            )

        workflow = DocumentWorkflow(
            config=WorkflowConfig(
                artifacts_dir=str(artifact_dir),
                save_artifacts=True,
                enable_extraction=True,
                output_path=str(output_path),
            ),
            loader=fake_loader,
            extractor=EnumExtractor(client=FakeClient()),
        )

        import asyncio

        async def run_workflow():
            return await workflow.run(file_path="/docs/spec.pdf")

        result = asyncio.run(run_workflow())

        assert result
        assert isinstance(result[0], ValidatedEnum)
        assert result[0].field == "risk_level"
        assert result[0].mapping == {"1": "低危", "2": "中危"}
        final_payload = json.loads(output_path.read_text(encoding="utf-8"))
        assert final_payload == [
            {
                "field": "risk_level",
                "mapping": {"1": "低危", "2": "中危"},
                "confidence": result[0].confidence,
            }
        ]
