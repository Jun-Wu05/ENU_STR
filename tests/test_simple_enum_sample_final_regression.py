"""End-to-end regression for the controlled simple enum sample."""

import asyncio
import json
from pathlib import Path

from src.detection.enum_detector import EnumDetector
from src.extraction.enum_extractor import EnumExtractor
from src.ingestion.cleaner import TextCleaner
from src.ingestion.loader import load_document
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.structure_splitter import StructureSplitter
from src.validation.enum_validator import EnumValidator
from src.workflow.document_workflow import DocumentWorkflow
from src.workflow.workflow_config import WorkflowConfig


SIMPLE_ENUM_DOCX = Path("data") / "simple_enum_sample.docx"


class StubClient:
    """Return deterministic JSON for each detected candidate."""

    def __call__(self, prompt: str):
        prompt_text = prompt.lower()
        if "title hint: event_level" in prompt_text:
            return {
                "text": (
                    '{"field":"event_level","mapping":{'
                    '"nil":"nil","low":"low","medium":"medium","high":"high","critical":"critical"}}'
                )
            }
        if "title hint: event_state" in prompt_text:
            return {
                "text": (
                    '{"field":"event_state","mapping":{'
                    '"risky":"risky","ignored":"ignored","processed":"processed"}}'
                )
            }
        if "title hint: 事件状态" in prompt_text:
            return {
                "text": (
                    '{"field":"event_state","mapping":{'
                    '"1":"有风险","2":"已处理","3":"已忽略"}}'
                )
            }
        if "title hint: 数据格式" in prompt_text:
            return {
                "text": (
                    '{"field":"data_format","mapping":{'
                    '"1":"JSON","2":"键值对","3":"结构化数据"}}'
                )
            }
        if "title hint: 风险等级" in prompt_text:
            return {
                "text": (
                    '{"field":"risk_level","mapping":{'
                    '"1":"低危","2":"中危","3":"高危","4":"严重"}}'
                )
            }
        return {"text": '{"field":"event_state","mapping":{"1":"有风险","2":"已处理"}}'}


class FlakyStubClient:
    """Simulate partial LLM success so rule fallback and final dedupe are exercised."""

    def __call__(self, prompt: str):
        prompt_text = prompt.lower()
        if "title hint: event_level" in prompt_text:
            return {
                "text": (
                    '{"field":"event_level","mapping":{'
                    '"1":"nil","2":"low","3":"medium","4":"high","5":"critical"}}'
                )
            }
        if "title hint: event_state" in prompt_text:
            return {
                "text": (
                    '{"field":"event_state","mapping":{'
                    '"risky":"risky","ignored":"ignored","processed":"processed"}}'
                )
            }
        if "title hint: 事件状态" in prompt_text:
            return {
                "text": (
                    '{"field":"event_state","mapping":{'
                    '"1":"有风险","2":"已处理","3":"已忽略"}}'
                )
            }
        if "title hint: 数据格式" in prompt_text:
            return {
                "text": (
                    '{"field":"data_format","mapping":{'
                    '"1":"JSON","2":"键值对","3":"结构化数据"}}'
                )
            }
        if "title hint: 风险等级" in prompt_text:
            raise TimeoutError("simulated LLM timeout")
        return {"text": '{"field":"event_state","mapping":{"1":"有风险","2":"已处理"}}'}


class TestSimpleEnumSampleFinalRegression:
    """Pin the final raw-field enum set on the simple DOCX sample."""

    def test_simple_enum_sample_final_results_keep_required_fields_and_unique_canonical_fields(
        self,
        tmp_path,
    ):
        assert SIMPLE_ENUM_DOCX.exists(), "Expected data/simple_enum_sample.docx to exist."

        workflow = DocumentWorkflow(
            config=WorkflowConfig(
                save_artifacts=True,
                artifacts_dir=str(tmp_path / "artifacts"),
                output_path=str(tmp_path / "enum_results.json"),
                enable_extraction=True,
            ),
            loader=load_document,
            cleaner=TextCleaner(),
            layout_analyzer=LayoutAnalyzer(),
            splitter=StructureSplitter(),
            detector=EnumDetector(),
            extractor=EnumExtractor(client=StubClient()),
            validator=EnumValidator(),
        )

        async def run_workflow():
            return await workflow.run(file_path=str(SIMPLE_ENUM_DOCX))

        result = asyncio.run(run_workflow())

        fields = [enum.field for enum in result]

        assert len(result) == 5
        assert fields == ["event_level", "event_state", "事件状态", "数据格式", "风险等级"]

        validated_payload = json.loads((tmp_path / "artifacts" / "validated.json").read_text(encoding="utf-8"))
        output_payload = json.loads((tmp_path / "enum_results.json").read_text(encoding="utf-8"))

        assert validated_payload["count"] == 5
        assert [item["field"] for item in validated_payload["items"]] == fields
        assert [item["orikey"] for item in output_payload] == fields
        assert [item["orikey"] for item in output_payload] == ["event_level", "event_state", "事件状态", "数据格式", "风险等级"]

    def test_simple_enum_sample_keeps_required_fields_when_llm_partially_fails(
        self,
        tmp_path,
    ):
        workflow = DocumentWorkflow(
            config=WorkflowConfig(
                save_artifacts=True,
                artifacts_dir=str(tmp_path / "artifacts_flaky"),
                output_path=str(tmp_path / "enum_results_flaky.json"),
                enable_extraction=True,
            ),
            loader=load_document,
            cleaner=TextCleaner(),
            layout_analyzer=LayoutAnalyzer(),
            splitter=StructureSplitter(),
            detector=EnumDetector(),
            extractor=EnumExtractor(client=FlakyStubClient()),
            validator=EnumValidator(),
        )

        async def run_workflow():
            return await workflow.run(file_path=str(SIMPLE_ENUM_DOCX))

        result = asyncio.run(run_workflow())

        fields = [enum.field for enum in result]

        assert fields == ["event_level", "event_state", "事件状态", "数据格式", "风险等级"]

        risk_level = next(enum for enum in result if enum.field == "风险等级")
        assert risk_level.mapping == {"1": "低危", "2": "中危", "3": "高危", "4": "严重"}
        assert risk_level.metadata["fallback_reason"] == "llm_unavailable_or_failed"

        event_state = next(enum for enum in result if enum.field == "event_state")
        assert event_state.mapping == {"risky": "risky", "ignored": "ignored", "processed": "processed"}
        raw_event_state = next(enum for enum in result if enum.field == "事件状态")
        assert raw_event_state.mapping == {"1": "有风险", "2": "已处理", "3": "已忽略"}
