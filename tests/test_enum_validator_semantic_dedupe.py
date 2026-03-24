"""Regression tests for semantic field normalization and deduplication."""

from src.extraction.extraction_models import EnumExtraction
from src.validation.enum_validator import EnumValidator


def make_extraction(*, candidate_id: str, field: str, title_hint: str):
    return EnumExtraction(
        candidate_id=candidate_id,
        field=field,
        mapping={"1": "低危", "2": "中危"},
        pattern_type="numeric_enum",
        source_text="1：低危\n2：中危",
        title_hint=title_hint,
        confidence=0.9,
        metadata={"prompt_version": "stage4_v1"},
    )


class TestEnumValidatorSemanticDedupe:
    """Pin the current behavior for preserving raw field names."""

    def test_keeps_semantically_equivalent_but_distinct_raw_field_names(self):
        validator = EnumValidator()
        extractions = [
            make_extraction(candidate_id="candidate_1", field="risk_level", title_hint="风险等级"),
            make_extraction(candidate_id="candidate_2", field="severity_level", title_hint="严重等级"),
        ]

        result = validator.validate_collection(extractions)

        assert len(result) == 2
        assert {item.field for item in result} == {"risk_level", "severity_level"}
