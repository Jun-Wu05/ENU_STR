"""Parsing tests for Stage 4 enum extraction."""

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.enum_extractor import EnumExtractor
from src.extraction.extraction_models import EnumExtraction


def make_candidate() -> EnumCandidate:
    """Create a minimal Stage 3 candidate for parsing tests."""
    return EnumCandidate(
        candidate_id="candidate_parse_001",
        node_id="node_parse_1",
        text="风险等级：\n1：低危\n2：中危",
        pattern_type="numeric_enum",
        items=[
            EnumItem(key="1", value="低危"),
            EnumItem(key="2", value="中危"),
        ],
        page_number=1,
        file_path="/docs/spec.pdf",
        file_type="pdf",
        parent_id="risk_section",
        title_hint="风险等级",
        confidence=0.88,
        metadata={"detector_version": "stage3_v1"},
    )


class TestEnumExtractorParsing:
    """Tests for Stage 4 JSON parsing and collection aggregation."""

    def test_extract_candidate_parses_direct_json_response(self):
        candidate = make_candidate()

        def client(_prompt: str):
            return {
                "text": (
                    '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'
                )
            }

        extractor = EnumExtractor(client=client)

        result = extractor.extract_candidate(candidate)

        assert isinstance(result, EnumExtraction)
        assert result.field == "risk_level"
        assert result.mapping == {"1": "低危", "2": "中危"}
        assert result.pattern_type == "numeric_enum"
        assert result.source_text == candidate.text

    def test_extract_candidate_parses_fenced_json_block(self):
        candidate = make_candidate()

        def client(_prompt: str):
            return {
                "content": (
                    "```json\n"
                    '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}\n'
                    "```"
                )
            }

        extractor = EnumExtractor(client=client)

        result = extractor.extract_candidate(candidate)

        assert isinstance(result, EnumExtraction)
        assert result.mapping == {"1": "低危", "2": "中危"}

    def test_extract_candidate_uses_rule_fallback_for_invalid_json(self):
        candidate = make_candidate()

        def client(_prompt: str):
            return {"text": "{not valid json"}

        extractor = EnumExtractor(client=client)

        result = extractor.extract_candidate(candidate)

        assert result is not None
        assert result.field == "风险等级"
        assert result.mapping == {"1": "低危", "2": "中危"}
        assert result.metadata["fallback_reason"] == "llm_unavailable_or_failed"

    def test_extract_candidate_falls_back_when_field_is_missing(self):
        candidate = make_candidate()

        def client(_prompt: str):
            return {"text": '{"mapping":{"1":"低危","2":"中危"}}'}

        extractor = EnumExtractor(client=client)

        result = extractor.extract_candidate(candidate)

        assert isinstance(result, EnumExtraction)
        assert result.field == "风险等级"

    def test_extract_candidate_uses_rule_fallback_for_invalid_mapping_or_too_few_items(self):
        candidate = make_candidate()

        def bad_mapping_client(_prompt: str):
            return {"text": '{"field":"risk_level","mapping":["低危","中危"]}'}

        def too_small_client(_prompt: str):
            return {"text": '{"field":"risk_level","mapping":{"1":"低危"}}'}

        bad_mapping_result = EnumExtractor(client=bad_mapping_client).extract_candidate(candidate)
        too_small_result = EnumExtractor(client=too_small_client).extract_candidate(candidate)

        assert bad_mapping_result is not None
        assert too_small_result is not None
        assert bad_mapping_result.field == "风险等级"
        assert too_small_result.field == "风险等级"

    def test_extract_collection_aggregates_multiple_successful_extractions(self):
        first = make_candidate()
        second = make_candidate()
        second.candidate_id = "candidate_parse_002"
        second.title_hint = "状态说明"
        second.pattern_type = "keyvalue_enum"
        second.text = "状态说明\nsuccess: 成功\nfailed: 失败"
        second.items = [
            EnumItem(key="success", value="成功"),
            EnumItem(key="failed", value="失败"),
        ]

        responses = {
            "candidate_parse_001": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}',
            "candidate_parse_002": '{"field":"status","mapping":{"success":"成功","failed":"失败"}}',
        }

        def client(prompt: str):
            if "candidate_parse_001" in prompt:
                return {"text": responses["candidate_parse_001"]}
            return {"text": responses["candidate_parse_002"]}

        extractor = EnumExtractor(client=client)

        results = extractor.extract_collection([first, second])

        assert len(results) == 2
        assert [result.field for result in results] == ["risk_level", "status"]
