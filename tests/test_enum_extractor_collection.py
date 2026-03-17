"""Collection-level tests for Stage 4 enum extraction."""

from src.detection.enum_models import EnumCandidate, EnumItem
from src.extraction.enum_extractor import EnumExtractor
from src.extraction.extraction_models import EnumExtraction


def make_candidate(
    candidate_id: str,
    *,
    text: str,
    pattern_type: str,
    title_hint: str,
    confidence: float,
    metadata: dict | None = None,
) -> EnumCandidate:
    """Create a minimal Stage 3 candidate for Stage 4 collection tests."""
    if pattern_type == "numeric_enum":
        items = [
            EnumItem(key="1", value="低危"),
            EnumItem(key="2", value="中危"),
        ]
    else:
        items = [
            EnumItem(key="success", value="成功"),
            EnumItem(key="failed", value="失败"),
        ]

    return EnumCandidate(
        candidate_id=candidate_id,
        node_id=f"{candidate_id}_node",
        text=text,
        pattern_type=pattern_type,
        items=items,
        page_number=1,
        file_path="/docs/spec.pdf",
        file_type="pdf",
        parent_id=f"{candidate_id}_parent",
        title_hint=title_hint,
        confidence=confidence,
        metadata=metadata or {"detector_version": "stage3_v1"},
    )


class TestEnumExtractorCollection:
    """Tests for collection extraction behavior and artifacts."""

    def test_extract_collection_preserves_stable_order(self):
        first = make_candidate(
            "candidate_001",
            text="风险等级：\n1：低危\n2：中危",
            pattern_type="numeric_enum",
            title_hint="风险等级",
            confidence=0.88,
        )
        second = make_candidate(
            "candidate_002",
            text="状态说明\nsuccess: 成功\nfailed: 失败",
            pattern_type="keyvalue_enum",
            title_hint="状态说明",
            confidence=0.77,
        )

        def client(prompt: str):
            if "candidate_001" in prompt:
                return {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}
            return {"text": '{"field":"status","mapping":{"success":"成功","failed":"失败"}}'}

        extractor = EnumExtractor(client=client)

        results = extractor.extract_collection([first, second])

        assert [result.candidate_id for result in results] == ["candidate_001", "candidate_002"]
        assert [result.field for result in results] == ["risk_level", "status"]

    def test_extract_collection_preserves_metadata_and_confidence_range(self):
        candidate = make_candidate(
            "candidate_003",
            text="风险等级：\n1：低危\n2：中危",
            pattern_type="numeric_enum",
            title_hint="风险等级",
            confidence=0.64,
            metadata={"detector_version": "stage3_v1", "source": "unit-test"},
        )

        def client(_prompt: str):
            return {"text": '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'}

        extractor = EnumExtractor(client=client)

        result = extractor.extract_collection([candidate])[0]

        assert isinstance(result, EnumExtraction)
        assert 0.0 <= result.confidence <= 1.0
        assert result.metadata["prompt_version"] == "stage4_v1"
        assert result.metadata["candidate_metadata"] == {
            "detector_version": "stage3_v1",
            "source": "unit-test",
        }
        assert result.metadata["raw_response"] == '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'
        assert result.metadata["page_number"] == 1
        assert result.metadata["file_path"] == "/docs/spec.pdf"
        assert result.metadata["file_type"] == "pdf"
        assert result.metadata["parent_id"] == "candidate_003_parent"

    def test_save_extractions_writes_json_artifact(self, tmp_path):
        extraction = EnumExtraction(
            candidate_id="candidate_004",
            field="risk_level",
            mapping={"1": "低危", "2": "中危"},
            pattern_type="numeric_enum",
            source_text="风险等级：\n1：低危\n2：中危",
            title_hint="风险等级",
            confidence=0.91,
            metadata={"prompt_version": "stage4_v1"},
        )
        extractor = EnumExtractor()
        output_path = tmp_path / "enum_extractions.json"

        extractor.save_extractions([extraction], output_path)

        saved = output_path.read_text(encoding="utf-8")
        assert '"field": "risk_level"' in saved
        assert '"candidate_id": "candidate_004"' in saved
