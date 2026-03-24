"""Minimal CLI for the Stage 1-6 document workflow."""

import argparse
import sys
from typing import Any, Sequence

from ..config import default_artifacts_dir, default_enum_results_path, load_project_environment
from ..workflow.workflow_config import WorkflowConfig
from ..workflow.workflow_runner import arun_document_workflow, run_document_workflow


class _CliProgressReporter:
    """Render simple workflow progress updates to stderr."""

    def __init__(self, stream=None) -> None:
        self.stream = stream or sys.stderr

    def _bar(self, current: int, total: int, *, width: int = 24) -> str:
        if total <= 0:
            total = 1
        clamped = max(0, min(current, total))
        filled = int(round(width * (clamped / total)))
        return "[" + "#" * filled + "-" * (width - filled) + "]"

    def _print(self, message: str) -> None:
        print(message, file=self.stream, flush=True)

    def __call__(self, payload: dict[str, Any]) -> None:
        event_type = payload.get("type")
        if event_type == "workflow_stage_started":
            stage_index = int(payload.get("stage_index", 0))
            stage_total = int(payload.get("stage_total", 0))
            stage_label = str(payload.get("stage_label", payload.get("stage_key", "Working")))
            self._print(f"{self._bar(stage_index - 1, stage_total)} {stage_index}/{stage_total} {stage_label}...")
            return

        if event_type == "workflow_stage_finished":
            stage_index = int(payload.get("stage_index", 0))
            stage_total = int(payload.get("stage_total", 0))
            stage_label = str(payload.get("stage_label", payload.get("stage_key", "Done")))
            detail = self._format_stage_detail(payload)
            suffix = f" ({detail})" if detail else ""
            self._print(f"{self._bar(stage_index, stage_total)} {stage_index}/{stage_total} {stage_label} done{suffix}")
            return

        if event_type == "extraction_candidate_started":
            current = int(payload.get("candidate_index", 0))
            total = int(payload.get("candidate_total", 0))
            title = str(payload.get("title_hint") or payload.get("candidate_id") or "unnamed candidate")
            self._print(f"  Extraction {current}/{total}: {title}")
            return

        if event_type == "llm_route_attempt_started":
            attempt_index = int(payload.get("attempt_index", 0))
            attempt_total = int(payload.get("attempt_total", 0))
            endpoint_name = str(payload.get("endpoint_name", "unknown"))
            model_name = str(payload.get("model_name", "unknown"))
            timeout = payload.get("timeout")
            retries = payload.get("max_retries")
            self._print(
                f"    LLM {attempt_index}/{attempt_total}: trying {endpoint_name} ({model_name}, timeout={timeout}s, retries={retries})"
            )
            return

        if event_type == "llm_route_attempt_finished":
            endpoint_name = str(payload.get("endpoint_name", "unknown"))
            status = str(payload.get("status", "unknown"))
            elapsed = payload.get("elapsed_seconds")
            error = payload.get("error")
            if status == "success":
                self._print(f"    LLM success: {endpoint_name} in {elapsed}s")
            else:
                detail = f": {error}" if error else ""
                self._print(f"    LLM {status}: {endpoint_name} after {elapsed}s{detail}")

    def _format_stage_detail(self, payload: dict[str, Any]) -> str:
        stage_key = payload.get("stage_key")
        if stage_key == "parse_document":
            page_count = payload.get("page_count")
            file_type = payload.get("file_type")
            return f"{page_count} pages, type={file_type}"
        if stage_key == "clean_document":
            return f"removed_chars={payload.get('total_removed_chars', 0)}"
        if stage_key == "analyze_layout":
            return f"blocks={payload.get('block_count', 0)}"
        if stage_key == "split_structure":
            return f"nodes={payload.get('node_count', 0)}"
        if stage_key == "detect_candidates":
            return f"candidates={payload.get('candidate_count', 0)}"
        if stage_key == "extract_enums":
            if not payload.get("extraction_enabled", True):
                return "extraction disabled"
            return f"extractions={payload.get('extraction_count', 0)}"
        if stage_key == "validate_enums":
            return f"validated={payload.get('validated_count', 0)}"
        if stage_key == "write_results":
            return f"output={payload.get('output_path', '')}"
        return ""


def _build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for workflow execution."""
    parser = argparse.ArgumentParser(
        description="Run the Stage 1-6 document workflow on a single file.",
    )
    parser.add_argument("file_path", help="Path to the source document.")
    parser.add_argument(
        "--artifacts-dir",
        default=default_artifacts_dir(),
        help="Directory used for optional workflow artifacts.",
    )
    parser.add_argument(
        "--save-artifacts",
        action="store_true",
        help="Persist intermediate Stage 1-6 workflow artifacts.",
    )
    parser.add_argument(
        "--disable-extraction",
        action="store_true",
        help="Stop after Stage 3 detection and return no Stage 4-6 results.",
    )
    parser.add_argument(
        "--output-path",
        default=default_enum_results_path(),
        help="Final JSON output path for validated enum results.",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable workflow progress output to stderr.",
    )
    return parser


def _format_mapping(mapping: dict[str, str]) -> str:
    """Format a mapping dictionary for concise CLI output."""
    return ", ".join(f"{key}={value}" for key, value in mapping.items())


def main(argv: Sequence[str] | None = None) -> int:
    """Run the workflow CLI and return a process exit code."""
    load_project_environment()
    parser = _build_parser()
    args = parser.parse_args(argv)

    config = WorkflowConfig(
        artifacts_dir=args.artifacts_dir,
        output_path=args.output_path,
        save_artifacts=args.save_artifacts,
        enable_extraction=not args.disable_extraction,
    )
    progress_callback = None if args.no_progress else _CliProgressReporter()

    try:
        enums = run_document_workflow(
            args.file_path,
            config=config,
            progress_callback=progress_callback,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Validated Enums: {len(enums)}")
    for enum in enums:
        print(f"- {enum.field}: {_format_mapping(enum.mapping)}")

    return 0


__all__ = [
    "arun_document_workflow",
    "run_document_workflow",
    "main",
]
