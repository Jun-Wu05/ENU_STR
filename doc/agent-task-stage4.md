# Stage 4（Enum Extraction）任务拆分文档

这份文档延续 Stage 3 的拆分方式，把 **Enum Extraction** 单独拆成可执行的小任务，方便按 `Planner / Coder / Tester / Reviewer` 四类 Agent 协作推进。

这次版本贴合当前仓库已经落地的 Stage 3 / Stage 4 起步代码：

- Stage 3 已产出 `src/detection/enum_models.py` 中的 `EnumCandidate`
- Stage 3 已产出 `src/detection/enum_detector.py` 中的 `EnumDetector`
- Stage 4 已有最小骨架：
  - `src/extraction/extraction_models.py`
  - `src/extraction/enum_extractor.py`

当前阶段的目标是把 **EnumCandidate -> EnumExtraction** 这条链路做成稳定模块，但暂时不进入 Stage 5（Schema Validator）和 Stage 6（JSON Output）。

---

# Stage 4 目标

这一阶段只做下面这条链路：

```plain
EnumCandidate[]
↓
Enum Extractor
↓
EnumExtraction[]
```

本阶段不做：

```plain
Schema Validator
JSON Output
最终落盘结果
```

---

# Stage 4 输入输出（贴合当前代码）

输入：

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

输出：

```python
EnumExtraction {
    candidate_id: str
    field: str
    mapping: Dict[str, str]
    pattern_type: str
    source_text: str
    title_hint: Optional[str]
    confidence: float
    metadata: dict
}
```

最小配置：

```python
ExtractionConfig {
    model_name: str
    min_mapping_size: int
    prompt_version: str
}
```

---

# Stage 4 文件结构（按当前仓库实际结构）

```plain
src/
__init__.py

src/detection/
__init__.py
enum_models.py
enum_detector.py

src/extraction/
__init__.py
extraction_models.py
enum_extractor.py

tests/test_extraction_models.py
tests/test_enum_extractor_prompt.py
tests/test_enum_extractor_collection.py
tests/test_stage4_pipeline.py
```

说明：

- 当前仓库已经存在 `src/extraction/` 最小骨架
- Stage 4 只消费 Stage 3 的 `EnumCandidate`
- 本阶段先把 prompt 组织、客户端注入接口、结果解析和最小过滤收好
- 不提前修改 Stage 5 / Stage 6 的目录和职责

---

# 当前代码基线

当前仓库中，Stage 4 开始前你已经具备这些可直接复用的对象：

1. `EnumItem`
2. `EnumCandidate`
3. `EnumDetector`
4. `EnumExtraction`
5. `ExtractionConfig`
6. `EnumExtractor` 最小骨架

其中最关键的是：

```python
EnumCandidate {
    candidate_id: str
    text: str
    pattern_type: str
    items: List[EnumItem]
    title_hint: Optional[str]
    confidence: float
    metadata: dict
}
```

所以 Stage 4 的重点不再是“识别是不是候选”，而是：

```plain
如何把候选稳定地组织成 prompt
如何把客户端返回结果解析为 EnumExtraction
如何在没有真实 API 时保持可测试骨架
```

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

# Task 1 — 创建 `src/extraction/` 包与 Extraction 数据模型

## Planner Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create Extraction Package and Data Models

目标：
为 Stage 4 建立最小可运行的 extraction 层。

涉及文件：
src/extraction/__init__.py
src/extraction/extraction_models.py

需要定义：
1. EnumExtraction
2. ExtractionConfig

请输出：
1. 为什么需要这些模型
2. 字段设计
3. 与 Stage 3 / Stage 5 的关系
```

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create Extraction Package and Data Models

涉及文件：
src/extraction/__init__.py
src/extraction/extraction_models.py

要求：
1. 创建 `src/extraction/__init__.py`
2. 使用 dataclass
3. 添加类型标注
4. 添加模块级 docstring
5. 实现：
   - EnumExtraction
   - ExtractionConfig

约束：
- 不实现提取逻辑
- 不写测试代码
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Extraction Models

涉及文件：
tests/test_extraction_models.py

测试内容：
1. EnumExtraction 可实例化
2. field / mapping / confidence / metadata 正确保留
3. ExtractionConfig 默认值正确
```

## Reviewer Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Extraction Data Models

审查范围：
- src/extraction/extraction_models.py
- tests/test_extraction_models.py
```

---

# Task 2 — 创建 EnumExtractor 类骨架

## Planner Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create EnumExtractor Skeleton

目标：
建立可注入客户端的提取器骨架。

涉及文件：
src/extraction/enum_extractor.py

类设计建议：
- __init__(self, client=None, config: Optional[ExtractionConfig] = None)
- build_prompt(self, candidate: EnumCandidate) -> str
- extract_candidate(self, candidate: EnumCandidate) -> Optional[EnumExtraction]
- extract_collection(self, candidates: List[EnumCandidate]) -> List[EnumExtraction]

请特别说明：
- 为什么 client 要可注入
- 为什么当前先不要绑定真实外部 API
```

## Coder Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create EnumExtractor Skeleton

涉及文件：
src/extraction/enum_extractor.py

要求：
1. 创建 EnumExtractor 类
2. 实现 __init__
3. 实现 build_prompt
4. 实现 extract_candidate / extract_collection 最小骨架
5. 添加 docstring 和类型标注

约束：
- 不调用真实外部 API
- 没有 client 时 extract_candidate 返回 None
- 不写测试代码
```

## Tester Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test EnumExtractor Skeleton

涉及文件：
tests/test_enum_extractor_collection.py

测试内容：
1. 可以创建 EnumExtractor 实例
2. build_prompt 可稳定返回字符串
3. 无 client 时 extract_candidate 返回 None
4. extract_collection 只汇总非空结果
```

## Reviewer Agent Prompt

```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review EnumExtractor Skeleton
```

---

# Task 3 — 规范化候选输入上下文

目标：
补一个轻量私有方法，把 `EnumCandidate` 中的标题、模式、items、source_text 规范成稳定输入上下文。

---

# Task 4 — 完善 build_prompt 模板

目标：
让 prompt 稳定包含：

- title_hint
- pattern_type
- candidate items
- source_text
- 返回 JSON 结构要求

---

# Task 5 — 设计客户端响应协议

目标：
约定 `client` 的最小调用方式和返回结果格式，但仍不绑定具体厂商 SDK。

---

# Task 6 — 实现响应解析方法

目标：
新增私有解析函数，把客户端返回内容解析成 `field + mapping`。

---

# Task 7 — 实现最小 field 推断回退

目标：
当客户端没有稳定给出 `field` 时，允许基于 `title_hint` 做一个最小回退。

---

# Task 8 — 实现最小 mapping 校验

目标：
保证提取结果里的 mapping 至少有 2 项，并且 key/value 非空。

---

# Task 9 — 将解析和校验接入 extract_candidate

目标：
让 `extract_candidate()` 在有 client 时完成：

```plain
build_prompt
→ client 调用
→ 响应解析
→ 最小校验
→ EnumExtraction
```

---

# Task 10 — 为 extract_candidate 增加 metadata 透传

目标：
把候选的 metadata、pattern_type、candidate_id 等透传进最终 `EnumExtraction`。

---

# Task 11 — 为 extract_candidate 增加基础 confidence

目标：
先做一个最小 confidence 传递或回退策略，不引入复杂评分体系。

---

# Task 12 — 完成 extract_collection 主逻辑

目标：
遍历候选列表，调用 `extract_candidate`，只保留非空结果。

---

# Task 13 — 增加 collection 级稳定顺序

目标：
保证 `extract_collection` 输出顺序稳定，便于测试和后续调试。

---

# Task 14 — 保存 extraction 调试产物

目标：
添加一个最小保存方法，把 `EnumExtraction[]` 以 JSON 形式落盘，便于 Stage 4 调试。

---

# Task 15 — Stage 4 直接输入集成测试

目标：
验证：

```plain
EnumCandidate[]
→ EnumExtractor.extract_collection
→ EnumExtraction[]
```

---

# Task 16 — Stage 3 → Stage 4 集成测试

目标：
验证：

```plain
NodeCollection
→ EnumDetector
→ EnumCandidate[]
→ EnumExtractor
→ EnumExtraction[]
```

这里只验证接口是否对齐，不扩到 Stage 5/6。

---

# Stage 4 任务完成检查清单

## Models

- [ ] Task 1: EnumExtraction / ExtractionConfig 模型

## Extractor

- [ ] Task 2: EnumExtractor 类骨架
- [ ] Task 3: 规范化候选输入上下文
- [ ] Task 4: 完善 build_prompt 模板
- [ ] Task 5: 设计客户端响应协议
- [ ] Task 6: 实现响应解析方法
- [ ] Task 7: 最小 field 回退
- [ ] Task 8: 最小 mapping 校验
- [ ] Task 9: 将解析和校验接入 extract_candidate
- [ ] Task 10: metadata 透传
- [ ] Task 11: confidence 处理
- [ ] Task 12: 完成 extract_collection 主逻辑
- [ ] Task 13: collection 稳定顺序
- [ ] Task 14: 保存 extraction 调试产物

## Integration

- [ ] Task 15: Stage 4 直接输入集成测试
- [ ] Task 16: Stage 3 → Stage 4 集成测试

---

# 说明

这份 Stage 4 拆解文档的设计原则是：

1. 直接复用当前 Stage 3 已存在的 `EnumCandidate`
2. 先把 `EnumExtractor` 做成稳定模块，不提前绑定真实外部 API
3. 先锁定 prompt、响应解析、最小校验三件核心事
4. 让 Stage 4 保持对 Stage 5/6 的清晰边界
5. 用 `test_stage4_pipeline.py` 把 Stage 4 自己跑通，再进入后续阶段
6. 尽量让 Stage 4 的 metadata 与 Stage 3 连续，减少后面层间改动
