"""Tests for Stage 6 JSON writer."""

import json

from src.output.json_writer import JsonWriter
from src.validation.validation_models import ValidatedEnum


def make_validated_enum(**overrides):
    payload = {
        "field": "risk_level",
        "mapping": {"1": "低危", "2": "中危"},
        "confidence": 0.87,
        "candidate_id": "candidate_1",
        "pattern_type": "numeric_enum",
        "source_text": "1：低危\n2：中危",
        "title_hint": "风险等级",
        "metadata": {"validator_version": "stage5_v1"},
    }
    payload.update(overrides)
    return ValidatedEnum(**payload)


class TestJsonWriter:
    """Tests for payload conversion and file writing."""

    def test_to_payload_contains_expected_output_fields(self):
        writer = JsonWriter()

        payload = writer.to_payload([make_validated_enum()])

        assert payload == [
            {
                "field": "risk_level",
                "mapping": {"1": "低危", "2": "中危"},
                "confidence": 0.87,
            }
        ]

    def test_write_outputs_expected_json_file_content(self, tmp_path):
        writer = JsonWriter(output_path=str(tmp_path / "enum_results.json"))

        written_path = writer.write(
            [
                make_validated_enum(),
                make_validated_enum(
                    field="severity_level",
                    mapping={"success": "成功", "failed": "失败"},
                    confidence=0.93,
                ),
            ]
        )

        assert written_path == tmp_path / "enum_results.json"
        payload = json.loads(written_path.read_text(encoding="utf-8"))
        assert payload == [
            {
                "field": "risk_level",
                "mapping": {"1": "低危", "2": "中危"},
                "confidence": 0.87,
            },
            {
                "field": "severity_level",
                "mapping": {"success": "成功", "failed": "失败"},
                "confidence": 0.93,
            },
        ]
