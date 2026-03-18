"""Minimal CLI for the Stage 1-6 document workflow."""

import argparse
import sys
from typing import Sequence

from ..config import default_artifacts_dir, default_enum_results_path, load_project_environment
from ..workflow.workflow_config import WorkflowConfig
from ..workflow.workflow_runner import arun_document_workflow, run_document_workflow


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

    try:
        enums = run_document_workflow(
            args.file_path,
            config=config,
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
