"""Stage 6 JSON writer for validated enum results."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import default_enum_results_path
from ..validation.validation_models import ValidatedEnum


class JsonWriter:
    """Write validated enums to JSON output files."""

    def __init__(self, output_path: str = default_enum_results_path()):
        """Initialize the writer with a default output path."""
        self.output_path = output_path

    def to_payload(self, enums: List[ValidatedEnum]) -> List[Dict[str, Any]]:
        """Convert validated enums to the final JSON payload."""
        return [
            {
                "field": enum.field,
                "mapping": enum.mapping,
                "confidence": enum.confidence,
            }
            for enum in enums
        ]

    def write(self, enums: List[ValidatedEnum], path: Optional[str] = None) -> Path:
        """Write validated enums to JSON and return the written path."""
        output_path = Path(path or self.output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = self.to_payload(enums)
        output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return output_path
