"""Tests for Stage 5 enum validation."""

from src.extraction.extraction_models import EnumExtraction
from src.validation.enum_validator import EnumValidator
from src.validation.validation_models import ValidatedEnum


def make_extraction(**overrides):
    payload = {
        "candidate_id": "candidate_1",
        "field": "risk_level",
        "mapping": {"1": "低危", "2": "中危"},
        "pattern_type": "numeric_enum",
        "source_text": "1：低危\n2：中危",
        "title_hint": "风险等级",
        "confidence": 0.82,
        "metadata": {"prompt_version": "stage4_v1"},
    }
    payload.update(overrides)
    return EnumExtraction(**payload)


class TestEnumValidator:
    """Tests for single-item validation and collection behavior."""

    def test_validate_extraction_returns_validated_enum_for_valid_input(self):
        validator = EnumValidator()

        result = validator.validate_extraction(make_extraction())

        assert isinstance(result, ValidatedEnum)
        assert result.field == "risk_level"
        assert result.mapping == {"1": "低危", "2": "中危"}
        assert result.confidence == 0.82

    def test_validate_extraction_rejects_empty_field(self):
        validator = EnumValidator()

        result = validator.validate_extraction(make_extraction(field="   "))

        assert result is None

    def test_validate_extraction_rejects_mapping_smaller_than_threshold(self):
        validator = EnumValidator(min_mapping_size=2)

        result = validator.validate_extraction(
            make_extraction(mapping={"1": "低危"})
        )

        assert result is None

    def test_validate_extraction_rejects_invalid_confidence(self):
        validator = EnumValidator()

        too_high = validator.validate_extraction(make_extraction(confidence=1.5))
        too_low = validator.validate_extraction(make_extraction(confidence=-0.1))

        assert too_high is None
        assert too_low is None

    def test_validate_collection_deduplicates_only_exact_same_raw_field_and_keeps_highest_confidence(self):
        validator = EnumValidator()
        extractions = [
            make_extraction(candidate_id="candidate_low", confidence=0.41),
            make_extraction(candidate_id="candidate_high", confidence=0.92),
            make_extraction(
                candidate_id="candidate_other",
                field="severity_level",
                mapping={"1": "低", "2": "高"},
                confidence=0.77,
            ),
        ]

        result = validator.validate_collection(extractions)

        assert len(result) == 2
        risk_level = next(item for item in result if item.field == "risk_level")
        assert risk_level.candidate_id == "candidate_high"
        assert risk_level.confidence == 0.92
        assert next(item for item in result if item.field == "severity_level").mapping == {"1": "低", "2": "高"}

    def test_validate_extraction_normalizes_mapping_and_drops_empty_pairs(self):
        validator = EnumValidator()

        result = validator.validate_extraction(
            make_extraction(
                mapping={
                    " 1 ": " 低危 ",
                    "": "忽略",
                    "2": "",
                    " 3 ": " 高危 ",
                }
            )
        )

        assert result is not None
        assert result.mapping == {"1": "低危", "3": "高危"}
