---

# Stage 3（Enum Detector）任务拆分文档

这份文档延续 Stage 2 的拆分方式，把 **Enum Candidate Detector** 单独拆成可执行的小任务，方便按 `Planner / Coder / Tester / Reviewer` 四类 Agent 协作推进。

这次版本是 **按当前仓库真实结构细化** 的，不再只写推荐目录，而是尽量贴合你现在已经落地的 Stage 2 代码：

- Stage 2 已产出 `src/ingestion/node_models.py` 中的 `TextNode` / `NodeCollection`
- Stage 2 已在 `TextNode.metadata` 中写入结构信息，例如：
  - `title`
  - `block_type`
  - `block_types`
  - `source_block_ids`
  - `chunk_index`
  - `chunk_count_hint`
- Stage 3 默认直接消费这些字段，不重复发明新的中间输入协议

---

# Stage 3 目标

这一阶段只做下面这条链路：

```plain
NodeCollection
↓
Enum Detector
↓
EnumCandidate[]
```

本阶段不做：

```plain
LLM Extraction
Schema Validator
JSON Output
```

---

# Stage 3 输入输出（贴合当前代码）

输入：

```python
NodeCollection {
    nodes: List[TextNode]
    file_path: Optional[str]
    file_type: Optional[str]
    total_nodes: int
    total_chars: int
}
```

输出：

```python
EnumCandidate {
    candidate_id: str
    node_id: str
    text: str
    pattern_type: str
    items: List[EnumItem]
    page_number: Optional[int]
    file_path: Optional[str]
    file_type: Optional[str]
    parent_id: Optional[str]
    title_hint: Optional[str]
    confidence: float
    metadata: dict
}
```

其中：

```python
EnumItem {
    key: str
    value: str
}
```

建议 `EnumCandidate.metadata` 至少包含：

```python
{
    "block_type": "...",
    "block_types": [...],
    "source_block_ids": [...],
    "match_count": int,
    "detector_version": "stage3_v1"
}
```

---

# Stage 3 文件结构（按当前仓库实际结构）

```plain
src/
__init__.py

src/ingestion/
document_models.py
cleaner.py
layout_analyzer.py
structure_splitter.py
node_models.py

src/detection/enum_models.py
src/detection/enum_detector.py
src/detection/__init__.py

tests/test_enum_models.py
tests/test_enum_detector_patterns.py
tests/test_enum_detector_scoring.py
tests/test_enum_detector_collection.py
tests/test_stage3_pipeline.py
```

说明：

- 当前仓库还没有 `src/detection/`，所以 Stage 3 的第一个真实动作就是新增这个 package
- 不修改 `src/ingestion/` 下已有的 Stage 2 数据模型，Stage 3 只消费它们
- 若后续需要运行全流程，建议再补：

```plain
src/pipeline/stage3_pipeline.py
```

但这不是 Stage 3 起步必须项
- 中间调试产物建议落到：

```plain
artifacts/enum_candidates.json
```

---

# 当前代码基线

当前仓库中，Stage 3 开始前你已经具备这些可直接复用的对象：

1. `ParsedDocument`
2. `CleanedDocument`
3. `LayoutDocument`
4. `TextNode`
5. `NodeCollection`

其中最关键的是：

```python
TextNode {
    node_id: str
    text: str
    metadata: Dict[str, Any]
    file_path: Optional[str]
    file_type: Optional[str]
    page_number: Optional[int]
    parent_id: Optional[str]
}
```

所以 Stage 3 不需要重新创造 `DocumentNode`，而是直接以 `TextNode` 为输入单位。

---

# 所有 Agent 的统一前置语句

每个 Prompt 开头都带上这段：

```plain
请遵守 AGENTS.md。

只执行当前任务。
不要实现其他任务。
不要修改未提及文件。
如果发现当前任务依赖缺失，只指出，不自行扩展范围。
```

---

# Task 1 — 创建 `src/detection/` 包与 EnumCandidate 数据模型

## Planner Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create Detection Package and EnumCandidate Data Models

目标：
为 Stage 3 建立最小可运行的 detection 层。

涉及文件：
src/detection/__init__.py
src/detection/enum_models.py

需要定义：
1. EnumItem
2. EnumCandidate
3. DetectionConfig（可选）

请输出：
1. 为什么需要这些模型
2. 字段设计
3. 与 Stage 2 / Stage 4 的关系
```

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create Detection Package and EnumCandidate Data Models

涉及文件：
src/detection/__init__.py
src/detection/enum_models.py

要求：
1. 创建 `src/detection/__init__.py`
1. 使用 dataclass
2. 添加类型标注
3. 添加模块级 docstring
4. 实现：
   - EnumItem
   - EnumCandidate
   - DetectionConfig（可选）

约束：
- 不实现检测逻辑
- 不写测试代码
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test EnumCandidate Data Models

涉及文件：
tests/test_enum_models.py

测试内容：
1. EnumItem 可实例化
2. EnumCandidate 可实例化
3. items / metadata / confidence 正确保留
4. DetectionConfig 默认值正确
```

## Reviewer Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review EnumCandidate Data Models

审查范围：
- src/detection/enum_models.py
- tests/test_enum_models.py
```

---

# Task 2 — 创建 EnumDetector 类骨架并对齐当前 Stage 2 输出

## Planner Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create EnumDetector Class Skeleton

目标：
创建枚举候选检测器骨架。

涉及文件：
src/detection/enum_detector.py

类设计建议：
- __init__(self, config: Optional[DetectionConfig] = None)
- detect_node(self, node: TextNode) -> Optional[EnumCandidate]
- detect_collection(self, collection: NodeCollection) -> List[EnumCandidate]

请特别说明：
- 如何消费 `TextNode.metadata`
- 如何利用 `title` / `block_types` / `source_block_ids`
```

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create EnumDetector Class Skeleton

涉及文件：
src/detection/enum_detector.py

要求：
1. 创建 EnumDetector 类
2. 实现 __init__
3. 实现 detect_node / detect_collection 最小骨架
4. 添加 docstring 和类型标注

约束：
- 不实现具体检测规则
- 不写测试代码
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test EnumDetector Class Skeleton

涉及文件：
tests/test_enum_detector_collection.py

测试内容：
1. 可以创建 EnumDetector 实例
2. detect_collection 接收 NodeCollection
3. 空输入返回空列表
```

## Reviewer Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review EnumDetector Class Skeleton
```

---

# Task 3 — 实现候选文本预清洗方法

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement normalize_candidate_text

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 normalize_candidate_text(self, text: str) -> str
2. 统一换行、压缩多余空格
3. 保留枚举分隔符，如 : ： | 、 .
4. 不要破坏 Stage 2 已经清洗好的中文冒号格式

约束：
- 不集成到主流程
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test normalize_candidate_text

涉及文件：
tests/test_enum_detector_patterns.py
```

---

# Task 4 — 实现数字枚举检测规则（优先适配当前 Stage 2 节点文本）

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Numeric Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 _detect_numeric_enum(self, text: str) -> Optional[List[EnumItem]]
2. 支持：
   - 1：低危
   - 2: 中危
   - 3、 高危
   - 1. low
3. 至少提取 2 组键值才视为候选
4. 能处理一个 TextNode 内含多行枚举的情况
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Numeric Enum Detection

涉及文件：
tests/test_enum_detector_patterns.py

测试用例：
1. 1：低危 / 2：中危 / 3：高危
2. 1: low / 2: medium
3. 单条枚举不通过
```

---

# Task 5 — 将数字枚举规则接入 detect_node

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate Numeric Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. detect_node 优先尝试数字枚举
2. 命中后生成 EnumCandidate
3. pattern_type = "numeric_enum"
```

---

# Task 6 — 实现 KeyValue 枚举检测规则

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement KeyValue Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 _detect_keyvalue_enum(self, text: str) -> Optional[List[EnumItem]]
2. 支持：
   - success: 成功
   - failed: 失败
   - pending: 待处理
3. key 支持字母、数字、下划线
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test KeyValue Enum Detection

涉及文件：
tests/test_enum_detector_patterns.py
```

---

# Task 7 — 将 KeyValue 枚举规则接入 detect_node

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate KeyValue Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. detect_node 在数字枚举后尝试 KeyValue
2. pattern_type = "keyvalue_enum"
```

---

# Task 8 — 实现表格型枚举检测规则

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Table Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 _detect_table_enum(self, text: str) -> Optional[List[EnumItem]]
2. 支持：
   - value | mapping
   - 1 | 低危
   - 2 | 中危
3. 自动跳过表头
4. 优先利用 Stage 2 里 `block_types` 包含 `table` 的节点
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Table Enum Detection

涉及文件：
tests/test_enum_detector_patterns.py
```

---

# Task 9 — 将表格型规则接入 detect_node

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate Table Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. detect_node 在 KeyValue 后尝试 table enum
2. pattern_type = "table_enum"
```

---

# Task 10 — 实现短列表枚举检测规则

## Planner Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement Short List Enum Detection

目标：
支持“普通资产 / 重要资产 / 核心资产”这类无显式 key 的枚举候选。

补充：
- 这类规则误报风险最高，所以必须结合 Stage 2 的 metadata 做约束
- 如果 `block_types` 全是 `paragraph`，阈值应更保守
```

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Short List Enum Detection

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 _detect_short_list_enum(self, text: str) -> Optional[List[EnumItem]]
2. 规则：
   - 连续短文本
   - 至少 3 项
   - 每项长度不超过阈值
3. 生成 key 可用字符串序号 1/2/3
4. 优先只在 list-like 节点上尝试，避免普通段落误报
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Short List Enum Detection

涉及文件：
tests/test_enum_detector_patterns.py
```

---

# Task 11 — 实现标题提示提取（贴合当前 metadata）

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Extract Title Hint for Candidate

涉及文件：
src/detection/enum_detector.py

要求：
1. 实现 _extract_title_hint(self, node: TextNode) -> Optional[str]
2. 优先从 node.metadata 读取 title
3. 其次从文本首行中推断
4. 保持和 Stage 2 的 `parent_id` / `title` 语义一致
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Title Hint Extraction

涉及文件：
tests/test_enum_detector_collection.py
```

---

# Task 12 — 实现候选置信度打分

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Candidate Confidence Scoring

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 _score_candidate(...)
2. 评分考虑：
   - items 数量
   - key/value 是否规则
   - 是否有 title_hint
   - 是否来自 list/table block
   - 是否来自多 block 合并节点
3. 输出 0~1 浮点数
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Candidate Scoring

涉及文件：
tests/test_enum_detector_scoring.py
```

---

# Task 13 — 实现最小候选过滤

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Candidate Filtering

涉及文件：
src/detection/enum_detector.py

要求：
1. 至少 2 项才保留
2. 空 key / 空 value 过滤
3. 低于 min_confidence 的候选丢弃
```

---

# Task 14 — 实现重复候选去重

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Candidate Deduplication

涉及文件：
src/detection/enum_detector.py

要求：
1. 对 detect_collection 结果去重
2. 基于 node_id + normalized text 或 items 哈希
3. 保留置信度更高的候选
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Candidate Deduplication

涉及文件：
tests/test_enum_detector_collection.py
```

---

# Task 15 — 完成 detect_node 主逻辑

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Complete detect_node

涉及文件：
src/detection/enum_detector.py

要求：
1. 顺序尝试：
   - numeric_enum
   - keyvalue_enum
   - table_enum
   - short_list_enum
2. 成功后构造 EnumCandidate
3. 填充 candidate_id / title_hint / confidence / metadata
4. 同步填充 page_number / file_path / file_type / parent_id
```

---

# Task 16 — 完成 detect_collection 主逻辑

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Complete detect_collection

涉及文件：
src/detection/enum_detector.py

要求：
1. 遍历 NodeCollection.nodes
2. 对每个 node 调用 detect_node
3. 汇总结果并去重
4. 返回 List[EnumCandidate]
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test detect_collection

涉及文件：
tests/test_enum_detector_collection.py

测试内容：
1. 混合节点只返回真正候选
2. 非候选节点不输出
3. 去重生效
```

---

# Task 17 — 保存 enum_candidates 调试产物

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Write Enum Candidates Artifact

涉及文件：
src/detection/enum_detector.py

要求：
1. 添加 save_candidates(self, candidates, path)
2. 产物格式为 JSON
3. 便于后续调试 Stage 3
4. 输出字段尽量贴近 EnumCandidate dataclass，避免二次转换
```

---

# Task 18 — Stage 3 端到端测试

## Planner Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Design Stage 3 End-to-End Test

目标：
验证从 Stage 2 输出的 NodeCollection 到 EnumCandidate[] 的完整链路。

链路：
NodeCollection
→ EnumDetector.detect_collection
→ EnumCandidate[]

建议同时补一条“真实 Stage 2 输出接入”的集成用例：

```plain
ParsedDocument
→ TextCleaner
→ LayoutAnalyzer
→ StructureSplitter
→ EnumDetector
```

这样可以直接验证 Stage 2/3 的接口是否对得上
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Implement Stage 3 End-to-End Test

涉及文件：
tests/test_stage3_pipeline.py

要求：
1. 构造包含标题、数字枚举、KeyValue、表格枚举、普通节点的 NodeCollection
2. 调用 EnumDetector.detect_collection
3. 验证：
   - 返回非空候选列表
   - pattern_type 正确
   - items 至少 2 个
   - title_hint / confidence / metadata 存在
   - 普通段落不会误报
4. 最好再加一个由 Stage 2 实时产出的 NodeCollection 进入 Stage 3 的样例
```

## Reviewer Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Stage 3 End-to-End Test

审查范围：
- tests/test_stage3_pipeline.py
- 必要时参考 src/detection/enum_detector.py
```

---

# Stage 3 任务完成检查清单

## Models

- [ ] Task 1: EnumCandidate / EnumItem / DetectionConfig 模型

## Detector

- [ ] Task 2: EnumDetector 类骨架
- [ ] Task 3: 候选文本预清洗
- [ ] Task 4: 数字枚举检测
- [ ] Task 5: 集成数字枚举检测
- [ ] Task 6: KeyValue 枚举检测
- [ ] Task 7: 集成 KeyValue 检测
- [ ] Task 8: 表格型枚举检测
- [ ] Task 9: 集成表格型检测
- [ ] Task 10: 短列表枚举检测
- [ ] Task 11: 标题提示提取
- [ ] Task 12: 候选置信度打分
- [ ] Task 13: 最小候选过滤
- [ ] Task 14: 候选去重
- [ ] Task 15: 完成 detect_node
- [ ] Task 16: 完成 detect_collection
- [ ] Task 17: 保存 enum_candidates 调试产物

## Integration

- [ ] Task 18: Stage 3 端到端测试

---

# 说明

这份 Stage 3 拆解文档的设计原则是：

1. 直接复用当前 Stage 2 已存在的 `TextNode` / `NodeCollection`
2. 先把 `Enum Detector` 单独做成稳定模块，不提前掺入 LLM
3. 检测规则按“模式识别 -> 候选构造 -> 过滤去重”顺序推进
4. 先锁定 `numeric / keyvalue / table / short list` 四类基础候选
5. 用 `test_stage3_pipeline.py` 把 Stage 3 单独跑通，再进入 Stage 4
6. 尽量让 Stage 3 的 metadata 和 Stage 2 的 metadata 语义连续，避免后面 Stage 4 再做大改
