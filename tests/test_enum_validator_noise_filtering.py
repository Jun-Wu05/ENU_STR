"""Noise-filtering tests for Stage 5 enum validation."""

from src.extraction.extraction_models import EnumExtraction
from src.validation.enum_validator import EnumValidator


def make_extraction(**overrides):
    payload = {
        "candidate_id": "candidate_noise_1",
        "field": "event_state",
        "mapping": {"1": "有风险", "2": "已处理", "3": "已忽略"},
        "pattern_type": "numeric_enum",
        "source_text": "事件状态\n1：有风险\n2：已处理\n3：已忽略",
        "title_hint": "事件状态",
        "confidence": 0.88,
        "metadata": {"prompt_version": "stage4_v1"},
    }
    payload.update(overrides)
    return EnumExtraction(**payload)


class TestEnumValidatorNoiseFiltering:
    """Tests for rejecting obvious documentation-like extractions."""

    def test_keeps_short_business_enum(self):
        validator = EnumValidator()

        result = validator.validate_extraction(make_extraction())

        assert result is not None
        assert result.field == "event_state"
        assert result.mapping == {"1": "有风险", "2": "已处理", "3": "已忽略"}

    def test_rejects_version_like_mapping(self):
        validator = EnumValidator()

        result = validator.validate_extraction(
            make_extraction(
                field="version",
                title_hint="版本",
                mapping={"1": "1.0.0", "2": "2.0.0"},
                source_text="版本\n1：1.0.0\n2：2.0.0",
            )
        )

        assert result is None

    def test_rejects_documentary_mapping_values(self):
        validator = EnumValidator()

        result = validator.validate_extraction(
            make_extraction(
                field="params",
                title_hint="API 说明",
                mapping={
                    "Body": "JSON 格式，其中包含 4 个字段",
                    "id": "必选，字符串，例 63845f41-b556-995a-c6e5",
                },
                source_text=(
                    "Body：JSON 格式，其中包含 4 个字段\n"
                    "id：必选，字符串，例 63845f41-b556-995a-c6e5"
                ),
            )
        )

        assert result is None

    def test_rejects_overly_generic_output_fields(self):
        validator = EnumValidator()

        for field_name in ("state", "level", "类型", "状态"):
            result = validator.validate_extraction(
                make_extraction(
                    field=field_name,
                    title_hint=field_name,
                    mapping={"1": "有风险", "2": "已处理"},
                    source_text=f"{field_name}\n1：有风险\n2：已处理",
                )
            )

            assert result is None

    def test_keeps_specific_compound_fields(self):
        validator = EnumValidator()

        result = validator.validate_extraction(
            make_extraction(
                field="authType",
                title_hint="authType",
                mapping={"1": "口令认证", "2": "二维码认证"},
                source_text="authType\n1：口令认证\n2：二维码认证",
            )
        )

        assert result is not None
        assert result.field == "authType"

    def test_rejects_low_value_output_fields(self):
        validator = EnumValidator()

        for field_name in ("file_type", "复现方式", "EventTypeDistInfo", "14 奇安信集团"):
            result = validator.validate_extraction(
                make_extraction(
                    field=field_name,
                    title_hint=field_name,
                    mapping={"1": "text", "2": "x-php"} if field_name == "file_type" else {"1": "统计 7 天内的数据", "2": "统计 30 天内的数据"},
                    source_text=f"{field_name}\n1：A\n2：B",
                )
            )

            assert result is None

    def test_rejects_identity_platform_description_mapping(self):
        validator = EnumValidator()

        result = validator.validate_extraction(
            make_extraction(
                field="assettype",
                title_hint="assettype",
                pattern_type="schema_row_enum",
                mapping={
                    "细分资产": "细分资产",
                    "操作系统主要分为": "操作系统主要分为",
                    "Linux\\AIX\\HP": "Linux\\AIX\\HP",
                    "Unix\\Windows": "Unix\\Windows",
                },
                source_text="assettype 资产类型 细分资产,操作系统主要分为\\nLinux\\AIX\\HP Unix\\Windows",
            )
        )

        assert result is None
