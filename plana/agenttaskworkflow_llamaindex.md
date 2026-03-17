# Workflow（LlamaIndex）任务拆分文档

这份文档把项目主编排层重构为 `LlamaIndex Reader + LlamaIndex Workflow + LlamaIndex OpenAILike` 的工作拆成可执行的小任务，方便继续按 `Planner / Coder / Tester / Reviewer` 四类 Agent 协作推进。

设计原则：
- 保留当前 `ingestion / detection / extraction` 已有实现
- 不推翻 `cleaner / layout / splitter / detector / extractor`
- 由 `LlamaIndex Workflow` 统一串联主流程
- Reader 继续沿用 LlamaIndex Reader
- Stage 4 LLM 抽取统一到 `OpenAILike`

---

# 目标架构

```plain
Input file
↓
LlamaIndex Reader
↓
ParsedDocument
↓
TextCleaner
↓
CleanedDocument
↓
LayoutAnalyzer
↓
StructureSplitter
↓
NodeCollection
↓
EnumDetector
↓
EnumCandidate[]
↓
EnumExtractor (OpenAILike)
↓
EnumExtraction[]
↓
Artifacts / CLI Output
```

---

# 推荐文件路径

```plain
src/workflow/__init__.py
src/workflow/workflow_config.py
src/workflow/workflow_events.py
src/workflow/document_workflow.py
src/workflow/workflow_runner.py

src/pipeline/__init__.py
src/pipeline/run_workflow.py

tests/test_workflow_events.py
tests/test_document_workflow_basic.py
tests/test_document_workflow_stages.py
tests/test_workflow_runner.py
tests/test_workflow_artifacts.py
tests/test_end_to_end_workflow.py
```

---

# Task 列表

# Task 1 — 创建 `src/workflow/` 包与 WorkflowConfig
目标：
- 建立 workflow 层目录
- 定义 `WorkflowConfig`
- 统一 artifact 与 OpenAILike 基础配置

# Task 2 — 定义 Workflow Events
目标：
- 为 Stage 1-4 定义事件对象
- 事件只包装阶段产物，不重写业务逻辑

# Task 3 — 创建 DocumentWorkflow 类骨架
目标：
- 建立基于 `LlamaIndex Workflow` 的主编排类
- 提供 `run(file_path=...)` 入口

# Task 4 — 接入 Stage 1 Reader 作为 Workflow 起点
目标：
- Workflow 调用现有 `loader.py`
- 产出 `ParsedDocumentEvent`

# Task 5 — 接入 TextCleaner step
目标：
- Workflow 调用 `TextCleaner`
- 产出 `CleanedDocumentEvent`

# Task 6 — 接入 LayoutAnalyzer step
目标：
- Workflow 调用 `LayoutAnalyzer`
- 产出 `LayoutDocumentEvent`

# Task 7 — 接入 StructureSplitter step
目标：
- Workflow 调用 `StructureSplitter`
- 产出 `NodeCollectionEvent`

# Task 8 — 接入 EnumDetector step
目标：
- Workflow 调用 `EnumDetector`
- 产出 `EnumCandidatesEvent`

# Task 9 — 接入 EnumExtractor step（OpenAILike）
目标：
- Workflow 调用 `EnumExtractor`
- 输出 `EnumExtractionsEvent`

# Task 10 — 统一 OpenAILike 配置装配
目标：
- 把 `api_base / api_key / model_name / temperature` 收敛到配置
- 不硬编码供应商细节

# Task 11 — 实现 WorkflowRunner
目标：
- 提供统一同步/异步运行入口
- 负责构建 workflow 与运行配置

# Task 12 — 实现 CLI / run script
目标：
- 提供 workflow 版命令行入口
- 支持输入文件、artifact 目录、是否启用 extraction

# Task 13 — 输出 Workflow 中间产物
目标：
- 落 `parsed / cleaned / layout / nodes / candidates / extractions` artifacts

# Task 14 — Stage 3 -> Stage 4 集成测试
目标：
- 锁定 `NodeCollection -> EnumDetector -> EnumExtractor` 接口

# Task 15 — Workflow 分阶段测试
目标：
- 验证事件流与 stage orchestration 正确
- 不依赖真实外网

# Task 16 — Workflow 端到端测试
目标：
- 从输入文档跑到 `EnumExtraction[]`
- 用 fake / mock OpenAILike client
- 验证 artifact 输出

---

# 第一批最适合立即推进的任务

建议先做 `Task 1-4`。

原因：
- 先把 workflow 目录、配置、事件、骨架搭起来
- 先接 Stage 1 起点，后面 cleaner/layout/splitter/detector/extractor 才有统一承接点
- 这批对现有业务模块侵入最小

---

# 第一批最小验收标准

## Task 1 — 创建 `src/workflow/` 包与 WorkflowConfig
- 新增：
  - `src/workflow/__init__.py`
  - `src/workflow/workflow_config.py`
- `WorkflowConfig` 至少包含：
  - `artifacts_dir`
  - `enable_extraction`
  - `save_artifacts`
  - `openailike_model_name`
  - `openailike_api_base`
  - `openailike_api_key`
- 可实例化
- 默认值合理
- 不绑定具体供应商名称

## Task 2 — 定义 Workflow Events
- 新增：
  - `src/workflow/workflow_events.py`
- 至少定义：
  - `StartDocumentEvent`
  - `ParsedDocumentEvent`
  - `CleanedDocumentEvent`
  - `LayoutDocumentEvent`
  - `NodeCollectionEvent`
  - `EnumCandidatesEvent`
  - `EnumExtractionsEvent`
- 每个事件只包装阶段核心产物

## Task 3 — 创建 DocumentWorkflow 类骨架
- 新增：
  - `src/workflow/document_workflow.py`
- 存在 `DocumentWorkflow` 类
- 真实继承 `LlamaIndex Workflow`
- 使用 `@step` 与 `async def`
- 提供 Stage 1-4 对应 step 骨架

## Task 4 — 接入 Stage 1 Reader 作为 Workflow 起点
- Workflow 能接收文件路径
- 能调用现有 `loader.py`
- 能产出 `ParsedDocumentEvent`
- 不修改现有 parser 业务实现

---

# 推荐的第一批修改范围

Coder：
- `src/workflow/__init__.py`
- `src/workflow/workflow_config.py`
- `src/workflow/workflow_events.py`
- `src/workflow/document_workflow.py`

Tester：
- `tests/test_workflow_events.py`
- `tests/test_document_workflow_basic.py`

Reviewer：
- 审 workflow 是否真实使用 `LlamaIndex Workflow`
- 审 workflow 是否合理复用现有 Stage 1-4 模块
