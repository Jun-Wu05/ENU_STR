"""CLI entry point for the workflow-backed validated enum pipeline."""

import sys

from src.pipeline.run_workflow import main


if __name__ == "__main__":
    sys.exit(main())
