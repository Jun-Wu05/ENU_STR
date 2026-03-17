"""Validation models for Stage 5 validated enums."""

from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ValidatedEnum(BaseModel):
    """Validated enum result after Stage 5 structural checks."""

    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=1)
    mapping: Dict[str, str]
    confidence: float = Field(ge=0.0, le=1.0)
    candidate_id: Optional[str] = None
    pattern_type: Optional[str] = None
    source_text: Optional[str] = None
    title_hint: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("field")
    @classmethod
    def strip_field(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("field must not be empty")
        return value
