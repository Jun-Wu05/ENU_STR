"""Convenience runners for the Stage 1-6 document workflow."""

import asyncio
from typing import Any, Optional

from .document_workflow import DocumentWorkflow
from .workflow_config import WorkflowConfig


async def arun_document_workflow(
    file_path: str,
    *,
    config: Optional[WorkflowConfig] = None,
    **workflow_kwargs: Any,
):
    """Run the document workflow asynchronously and return validated enums."""
    workflow = DocumentWorkflow(config=config, **workflow_kwargs)
    return await workflow.run(file_path=file_path)


def run_document_workflow(
    file_path: str,
    *,
    config: Optional[WorkflowConfig] = None,
    **workflow_kwargs: Any,
):
    """Run the document workflow synchronously and return validated enums."""
    return asyncio.run(
        arun_document_workflow(
            file_path,
            config=config,
            **workflow_kwargs,
        )
    )
