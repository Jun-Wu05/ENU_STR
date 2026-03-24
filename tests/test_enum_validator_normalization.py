"""Regression tests for field normalization and schema-style noise filtering."""

from src.extraction.extraction_models import EnumExtraction
from src.validation.enum_validator import EnumValidator


class TestEnumValidatorNormalization:
    """Pin raw field preservation and canonical metadata behavior."""

    def test_preserves_raw_fields_and_records_canonical_metadata(self):
        validator = EnumValidator()
        extraction = EnumExtraction(
            candidate_id="candidate_norm_1",
            field="eventState",
            mapping={"1": "有风险", "2": "已处理", "3": "已忽略"},
            pattern_type="numeric_enum",
            source_text="事件状态\n1：有风险\n2：已处理\n3：已忽略",
            title_hint="事件状态",
            confidence=0.92,
            metadata={"prompt_version": "stage4_v1"},
        )

        result = validator.validate_extraction(extraction)

        assert result is not None
        assert result.field == "eventState"
        assert result.metadata["canonical_field"] == "event_state"
        assert result.metadata["source_field"] == "eventState"


class TestEnumValidatorSchemaExamples:
    """Pin rejection of schema/example rows that are not real enums."""

    def test_rejects_schema_example_values_even_when_field_looks_valid(self):
        validator = EnumValidator()
        extraction = EnumExtraction(
            candidate_id="candidate_schema_1",
            field="event_level",
            mapping={
                "字段名": "类型",
                "说明": "示例",
                "示例": "nil / low / medium / high / critical",
            },
            pattern_type="table_enum",
            source_text="字段名 类型 说明 示例",
            title_hint="事件枚举表",
            confidence=0.86,
            metadata={"prompt_version": "stage4_v1"},
        )

        result = validator.validate_extraction(extraction)

        assert result is None


class TestEnumValidatorCanonicalDedupe:
    """Pin deduplication only within the same raw field name."""

    def test_keeps_distinct_raw_field_variants_separate(self):
        validator = EnumValidator()
        extractions = [
            EnumExtraction(
                candidate_id="candidate_event_state_a",
                field="event_state",
                mapping={"1": "有风险", "2": "已处理", "3": "已忽略"},
                pattern_type="numeric_enum",
                source_text="事件状态\n1：有风险\n2：已处理\n3：已忽略",
                title_hint="事件状态",
                confidence=0.91,
                metadata={"prompt_version": "stage4_v1"},
            ),
            EnumExtraction(
                candidate_id="candidate_event_state_b",
                field="eventState",
                mapping={"risky": "risky", "ignored": "ignored", "processed": "processed"},
                pattern_type="schema_row_enum",
                source_text="event_state string 事件状态 risky / ignored / processed",
                title_hint="event_state",
                confidence=0.89,
                metadata={"prompt_version": "stage4_v1"},
            ),
        ]

        result = validator.validate_collection(extractions)

        assert len(result) == 2
        assert [item.field for item in result] == ["eventState", "event_state"]
