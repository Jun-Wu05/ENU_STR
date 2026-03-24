"""CLI regression for the controlled simple enum sample."""

from pathlib import Path
from unittest.mock import patch

from src.pipeline.run_workflow import main
from src.validation.validation_models import ValidatedEnum


SIMPLE_ENUM_DOCX = Path("data") / "simple_enum_sample.docx"


class TestSimpleEnumSampleCli:
    """Ensure the CLI summary still reports multiple enums for the sample docx."""

    @patch("src.pipeline.run_workflow.run_document_workflow")
    def test_main_reports_multiple_sample_enums(self, mock_run_document_workflow, capsys):
        sample_path = str(SIMPLE_ENUM_DOCX)
        mock_run_document_workflow.return_value = [
            ValidatedEnum(
                field="event_state",
                mapping={"1": "有风险", "2": "已处理", "3": "已忽略"},
                confidence=0.93,
                candidate_id="sample-1",
                pattern_type="numeric_enum",
                source_text="事件状态\n1：有风险\n2：已处理\n3：已忽略",
                title_hint="事件状态",
            ),
            ValidatedEnum(
                field="data_format",
                mapping={"1": "JSON", "2": "键值对", "3": "结构化数据"},
                confidence=0.92,
                candidate_id="sample-2",
                pattern_type="short_list_enum",
                source_text="数据格式\n1：JSON\n2：键值对\n3：结构化数据",
                title_hint="数据格式",
            ),
            ValidatedEnum(
                field="event_level",
                mapping={
                    "nil": "nil",
                    "low": "low",
                    "medium": "medium",
                    "high": "high",
                    "critical": "critical",
                },
                confidence=0.94,
                candidate_id="sample-3",
                pattern_type="table_enum",
                source_text="event_level",
                title_hint="事件枚举表",
            ),
            ValidatedEnum(
                field="risk_level",
                mapping={"1": "低危", "2": "中危", "3": "高危", "4": "严重"},
                confidence=0.91,
                candidate_id="sample-4",
                pattern_type="numeric_enum",
                source_text="风险等级\n1：低危\n2：中危\n3：高危\n4：严重",
                title_hint="风险等级",
            ),
        ]

        exit_code = main([sample_path])
        captured = capsys.readouterr()

        assert exit_code == 0
        mock_run_document_workflow.assert_called_once()
        assert mock_run_document_workflow.call_args.args[0] == sample_path

        config = mock_run_document_workflow.call_args.kwargs["config"]
        assert config.artifacts_dir == "artifacts/latest"
        assert config.output_path == "artifacts/latest/enum_results.json"

        assert "Validated Enums: 4" in captured.out
        assert "event_state" in captured.out
        assert "data_format" in captured.out
        assert "risk_level" in captured.out
        assert "event_level" in captured.out
