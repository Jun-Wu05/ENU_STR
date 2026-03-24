"""Tests for workflow runner helpers and minimal CLI smoke behavior."""

from unittest.mock import patch

from src.validation.validation_models import ValidatedEnum
from src.pipeline.run_workflow import main
from src.workflow.workflow_config import WorkflowConfig
from src.workflow.workflow_runner import arun_document_workflow, run_document_workflow


class FakeWorkflow:
    """Minimal async workflow stub for runner tests."""

    init_args = None
    run_calls = []

    def __init__(self, config=None, **workflow_kwargs):
        self.config = config
        self.workflow_kwargs = workflow_kwargs
        FakeWorkflow.init_args = (config, workflow_kwargs)

    async def run(self, *, file_path: str):
        FakeWorkflow.run_calls.append(file_path)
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


class TestWorkflowRunner:
    """Tests for sync/async workflow runner entrypoints."""

    @patch("src.workflow.workflow_runner.DocumentWorkflow", FakeWorkflow)
    def test_arun_document_workflow_returns_extractions(self):
        import asyncio

        FakeWorkflow.run_calls = []
        config = WorkflowConfig()

        result = asyncio.run(
            arun_document_workflow(
                "/docs/spec.pdf",
                config=config,
                loader="fake-loader",
            )
        )

        assert len(result) == 1
        assert result[0].field == "risk_level"
        assert FakeWorkflow.run_calls == ["/docs/spec.pdf"]
        assert FakeWorkflow.init_args[0] == config
        assert FakeWorkflow.init_args[1]["loader"] == "fake-loader"

    @patch("src.workflow.workflow_runner.DocumentWorkflow", FakeWorkflow)
    def test_run_document_workflow_returns_extractions(self):
        FakeWorkflow.run_calls = []

        result = run_document_workflow("/docs/spec.pdf")

        assert len(result) == 1
        assert result[0].mapping == {"1": "低危", "2": "中危"}
        assert FakeWorkflow.run_calls == ["/docs/spec.pdf"]

    @patch("src.workflow.workflow_runner.DocumentWorkflow", FakeWorkflow)
    def test_run_document_workflow_passes_progress_callback(self):
        FakeWorkflow.run_calls = []
        progress_callback = lambda payload: payload

        run_document_workflow("/docs/spec.pdf", progress_callback=progress_callback)

        assert FakeWorkflow.init_args[1]["progress_callback"] is progress_callback


class TestRunWorkflowCli:
    """Minimal smoke tests for the CLI layer."""

    @patch("src.pipeline.run_workflow.run_document_workflow")
    def test_main_returns_zero_and_prints_summary(self, mock_run_document_workflow, capsys):
        mock_run_document_workflow.return_value = [
            ValidatedEnum(
                field="risk_level",
                mapping={"1": "低危", "2": "中危"},
                confidence=0.91,
                candidate_id="candidate_1",
                pattern_type="numeric_enum",
                source_text="1：低危\n2：中危",
            )
        ]

        exit_code = main(["/docs/spec.pdf"])
        captured = capsys.readouterr()

        assert exit_code == 0
        assert "Validated Enums: 1" in captured.out
        assert "risk_level" in captured.out
