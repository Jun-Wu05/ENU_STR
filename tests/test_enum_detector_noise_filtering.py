"""Noise-filtering tests for Stage 3 enum detection."""

from src.detection.enum_detector import EnumDetector
from src.ingestion.node_models import TextNode


def make_node(text: str, *, block_type: str = "paragraph", title: str | None = None) -> TextNode:
    return TextNode(
        node_id="noise_node",
        text=text,
        metadata={**({"title": title} if title else {}), "block_type": block_type},
        file_path="data/word_long.pdf",
        file_type="pdf",
        page_number=3,
        parent_id="section_noise",
    )


class TestEnumDetectorNoiseFiltering:
    """Regression tests for obvious non-enum sections in long documents."""

    def test_rejects_api_description_style_paragraphs(self):
        detector = EnumDetector()
        node = make_node(
            "API 说明 所有 HTTP API 均使用 JSONRPC 调用方式，其中：\n"
            "Body：JSON 格式，其中包含 4 个字段\n"
            "id：必选，字符串，例 63845f41-b556-995a-c6e5\n"
            "jsonrpc：必选，字符串，永远是 \"2.0\"\n"
            "method：请求方法，必选，字符串，参考不同功能的 API 文档\n"
            "params：请求参数，可选，字典，参考不同功能的 API 文档",
            block_type="paragraph",
            title="技术文档 HTTP API 文档",
        )

        assert detector.detect_node(node) is None

    def test_keeps_real_event_state_enum(self):
        detector = EnumDetector()
        node = make_node(
            "事件状态\n1：有风险\n2：已处理\n3：已忽略",
            block_type="list",
            title="事件状态",
        )

        candidate = detector.detect_node(node)

        assert candidate is not None
        assert candidate.pattern_type == "numeric_enum"
        assert [(item.key, item.value) for item in candidate.items] == [
            ("1", "有风险"),
            ("2", "已处理"),
            ("3", "已忽略"),
        ]

    def test_keeps_real_data_format_enum(self):
        detector = EnumDetector()
        node = make_node(
            "数据格式\njson\n键值对\n结构化数据",
            block_type="list",
            title="数据格式",
        )

        candidate = detector.detect_node(node)

        assert candidate is not None
        assert candidate.pattern_type == "short_list_enum"
        assert [item.value for item in candidate.items] == [
            "json",
            "键值对",
            "结构化数据",
        ]
