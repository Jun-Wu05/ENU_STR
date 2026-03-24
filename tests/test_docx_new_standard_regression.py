"""Regression coverage for the two DOCX samples under the new acceptance standard."""

import json
import subprocess
import sys
from pathlib import Path


SIMPLE_ENUM_DOCX = Path("data") / "simple_enum_sample.docx"
APPENDIX_ENUM_DOCX = Path("data") / "附录枚举值测试.docx"


def _run_main(file_path: Path, artifacts_dir: Path, output_path: Path) -> subprocess.CompletedProcess[str]:
    """Run the real CLI so the regression tracks end-to-end behavior."""
    return subprocess.run(
        [
            sys.executable,
            "main.py",
            str(file_path),
            "--save-artifacts",
            "--artifacts-dir",
            str(artifacts_dir),
            "--output-path",
            str(output_path),
        ],
        cwd=str(Path.cwd()),
        capture_output=True,
        text=True,
        check=False,
    )


class TestDocxNewStandardRegression:
    """Pin the new DOCX acceptance standard with real pipeline runs."""

    def test_simple_enum_sample_should_keep_original_field_names(
        self,
        tmp_path,
    ):
        artifacts_dir = tmp_path / "simple_artifacts"
        output_path = tmp_path / "simple_results.json"

        run = _run_main(SIMPLE_ENUM_DOCX, artifacts_dir, output_path)

        assert run.returncode == 0, run.stdout + run.stderr

        output_payload = json.loads(output_path.read_text(encoding="utf-8"))
        fields = [item["orikey"] for item in output_payload]

        assert set(fields) == {"事件状态", "数据格式", "event_level", "event_state", "风险等级"}
        assert set(output_payload[0].keys()) == {"orikey", "data"}

    def test_appendix_enum_docx_should_keep_authType_and_field_mapping_shape(
        self,
        tmp_path,
    ):
        artifacts_dir = tmp_path / "appendix_artifacts"
        output_path = tmp_path / "appendix_results.json"

        run = _run_main(APPENDIX_ENUM_DOCX, artifacts_dir, output_path)

        assert run.returncode == 0, run.stdout + run.stderr

        output_payload = json.loads(output_path.read_text(encoding="utf-8"))
        validated_payload = json.loads((artifacts_dir / "validated.json").read_text(encoding="utf-8"))
        fields = [item["orikey"] for item in output_payload]

        assert len(output_payload) >= 6
        assert "authType" in fields

        auth_type = next(item for item in output_payload if item["orikey"] == "authType")
        assert auth_type["data"]["1"] == "口令认证"
        assert auth_type["data"]["6"] == "短信认证"
        assert auth_type["data"]["16"] == "客户端签名检查"
        assert set(output_payload[0].keys()) == {"orikey", "data"}
        assert validated_payload["count"] >= 6
        assert any(item["field"] == "authType" for item in validated_payload["items"])
