"""Regression coverage for `data/附录枚举值测试.docx`."""

from pathlib import Path

from src.detection.enum_detector import EnumDetector
from src.extraction.enum_extractor import EnumExtractor
from src.extraction.extraction_models import ExtractionConfig
from src.ingestion.cleaner import TextCleaner
from src.ingestion.layout_analyzer import LayoutAnalyzer
from src.ingestion.loader import load_document
from src.ingestion.structure_splitter import StructureSplitter
from src.validation.enum_validator import EnumValidator


APPENDIX_DOCX = Path("data") / "附录枚举值测试.docx"


def test_appendix_docx_produces_expected_enums():
    assert APPENDIX_DOCX.exists(), "Expected data/附录枚举值测试.docx to exist."

    document = load_document(str(APPENDIX_DOCX))
    cleaned = TextCleaner().clean_document(document)
    layout = LayoutAnalyzer().analyze_document(cleaned)
    nodes = StructureSplitter().split_document(layout)

    detector = EnumDetector()
    candidates = detector.detect_collection(nodes)

    extractor = EnumExtractor(config=ExtractionConfig(use_llamaindex_openai_like=False))
    validator = EnumValidator()

    validated = []
    for candidate in candidates:
        extraction = extractor.extract_candidate(candidate)
        assert extraction is not None
        validated_enum = validator.validate_extraction(extraction)
        assert validated_enum is not None
        validated.append(validated_enum)

    fields = {item.field for item in validated}
    assert fields == {
        "accessResult",
        "actionType",
        "appRunmode",
        "authResult",
        "authType",
        "clientType",
        "deviceType",
        "isSuccess",
        "返回码",
    }

    validated_map = {item.field: item.mapping for item in validated}
    assert validated_map["clientType"] == {
        "1": "未知设备",
        "2": "Windows",
        "3": "Linux",
        "4": "Mac",
        "5": "移动设备",
    }
    assert validated_map["isSuccess"] == {
        "0": "失败",
        "1": "成功",
        "2": "等待后续认证",
    }
    assert validated_map["appRunmode"] == {
        "1": "B/S",
        "2": "C/S",
    }
    assert validated_map["返回码"]["2000"] == "操作成功"
    assert validated_map["返回码"]["6006"] == "用户名或密码错误"
    assert validated_map["返回码"]["6074"] == "设备处于锁定状态,禁止登录"
