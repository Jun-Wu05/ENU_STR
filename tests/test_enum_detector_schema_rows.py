"""Regression tests for flattened schema-row enum detection."""

from src.detection.enum_detector import EnumDetector
from src.ingestion.node_models import NodeCollection, TextNode


def make_schema_node(text: str) -> TextNode:
    return TextNode(
        node_id="schema_node",
        text=text,
        metadata={"block_type": "paragraph"},
        file_path="data/word_long.pdf",
        file_type="pdf",
        page_number=32,
        parent_id="page_32",
    )


class TestEnumDetectorSchemaRows:
    """Coverage for flattened table/schema rows in long PDFs."""

    def test_detects_multiple_schema_row_enums_from_one_node(self):
        detector = EnumDetector()
        node = make_schema_node(
            "\n".join(
                [
                    "host_id int 资产唯一标识符 190",
                    "event_level string 事件等级 nil / low / medium / high / critical",
                    "event_state string 事件状态 risky / ignored / processed",
                    "event_create_time timestamp 事件创建时间 2022-01-11 11:19:26",
                ]
            )
        )
        collection = NodeCollection(
            nodes=[node],
            file_path="data/word_long.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)
        titles = {candidate.title_hint for candidate in candidates}
        pattern_types = {candidate.pattern_type for candidate in candidates}

        assert len(candidates) >= 2
        assert "event_level" in titles
        assert "event_state" in titles
        assert "schema_row_enum" in pattern_types
        assert any(
            [item.value for item in candidate.items] == ["nil", "low", "medium", "high", "critical"]
            for candidate in candidates
        )
        assert any(
            [item.value for item in candidate.items] == ["risky", "ignored", "processed"]
            for candidate in candidates
        )

    def test_detects_multiline_numeric_schema_row_enum_from_pdf_style_table(self):
        detector = EnumDetector()
        node = make_schema_node(
            "\n".join(
                [
                    "14 奇安信集团",
                    "simplepasswdtype 弱密码类型和原因 弱密码类型主要分为以下几",
                    "类，非完全对应，部分密码存在多种问题：1、 已匹配弱密码集",
                    "2、 密码与账号相同",
                    "3、 不符合密码四选三复杂度要求",
                    "4、 命中常见弱密码",
                    "5、 密码长度小于8",
                    "无需过滤",
                ]
            )
        )
        collection = NodeCollection(
            nodes=[node],
            file_path="data/表格枚举值测试.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)

        assert len(candidates) == 1
        assert all(candidate.title_hint != "14 奇安信集团" for candidate in candidates)
        target = next((candidate for candidate in candidates if candidate.title_hint == "simplepasswdtype"), None)
        assert target is not None
        assert target.pattern_type == "schema_row_enum"
        assert [item.key for item in target.items] == ["1", "2", "3", "4", "5"]
        assert [item.value for item in target.items] == [
            "已匹配弱密码集",
            "密码与账号相同",
            "不符合密码四选三复杂度要求",
            "命中常见弱密码",
            "密码长度小于8",
        ]

    def test_detects_split_pdf_schema_row_enum_across_adjacent_nodes(self):
        detector = EnumDetector()
        first = make_schema_node(
            "\n".join(
                [
                    "14 奇安信集团",
                    "simplepasswdtype 弱密码类型和原因 弱密码类型主要分为以下几",
                    "类，非完全对应，部分密码存在多种问题：1、 已匹配弱密码集",
                ]
            )
        )
        first.node_id = "schema_node_a"
        first.metadata["title"] = "14 奇安信集团"
        first.metadata["chunk_index"] = 1

        second = make_schema_node(
            "\n".join(
                [
                    "2、 密码与账号相同",
                    "3、 不符合密码四选三复杂度要求",
                    "4、 命中常见弱密码",
                    "5、 密码长度小于8",
                    "无需过滤",
                ]
            )
        )
        second.node_id = "schema_node_b"
        second.metadata["title"] = "14 奇安信集团"
        second.metadata["chunk_index"] = 2

        collection = NodeCollection(
            nodes=[first, second],
            file_path="data/表格枚举值测试.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)

        assert len(candidates) == 1
        target = candidates[0]
        assert target.title_hint == "simplepasswdtype"
        assert target.pattern_type == "schema_row_enum"
        assert [item.key for item in target.items] == ["1", "2", "3", "4", "5"]
        assert [item.value for item in target.items] == [
            "已匹配弱密码集",
            "密码与账号相同",
            "不符合密码四选三复杂度要求",
            "命中常见弱密码",
            "密码长度小于8",
        ]

    def test_detects_multiline_short_value_schema_row_for_accounttype(self):
        detector = EnumDetector()
        node = make_schema_node(
            "\n".join(
                [
                    "14 奇安信集团",
                    "accounttype 账号类型 特权账号",
                    "批量账号 应用账号",
                    "巡检账号 auot_changepass 是否设置自动改密 非自动改密，表示密码由管理",
                ]
            )
        )
        collection = NodeCollection(
            nodes=[node],
            file_path="data/表格枚举值测试.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)

        target = next((candidate for candidate in candidates if candidate.title_hint == "accounttype"), None)
        assert target is not None
        assert target.pattern_type == "schema_row_enum"
        assert [item.key for item in target.items] == [
            "特权账号",
            "批量账号",
            "应用账号",
            "巡检账号",
        ]
        assert [item.value for item in target.items] == [
            "特权账号",
            "批量账号",
            "应用账号",
            "巡检账号",
        ]

    def test_rejects_assettype_style_descriptive_platform_list(self):
        detector = EnumDetector()
        node = make_schema_node(
            "\n".join(
                [
                    "assettype 资产类型 细分资产",
                    "操作系统主要分为",
                    "Linux\\AIX\\HP Unix\\Windows",
                ]
            )
        )
        collection = NodeCollection(
            nodes=[node],
            file_path="data/表格枚举值测试.pdf",
            file_type="pdf",
        )

        candidates = detector.detect_collection(collection)

        assert all(candidate.title_hint != "assettype" for candidate in candidates)
