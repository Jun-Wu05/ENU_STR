好的，我来根据你代码的实际顺序，重构这个 Stage 2 任务拆分文档：

---

# Stage 2（Cleaner + Layout + Splitter）完整 20 个最小任务 Prompt（基于实际代码顺序）
这 20 个任务基于你的实际代码实现顺序，确保每个任务都符合你已有的代码结构。

---

# Stage 2 目标
这一阶段只做下面这条链路：

```plain
ParsedDocument
↓
Cleaner
↓
CleanedDocument
↓
Layout Analyzer
↓
LayoutBlock[]
↓
Structure Splitter
↓
TextNode[] / NodeCollection
```

本阶段不做：

```plain
Enum Detector
LLM Extraction
Schema Validator
JSON Output
```

---

# Stage 2 文件结构（基于你的实现）
```plain
src/ingestion/clean_models.py      # CleanedPage, CleanedDocument, CleaningConfig
src/ingestion/cleaner.py            # TextCleaner 类，包含所有清洗规则
src/ingestion/layout_models.py      # LayoutBlockType, LayoutBlock, LayoutPage, LayoutDocument
src/ingestion/layout_analyzer.py    # LayoutAnalyzer 类
src/ingestion/node_models.py        # TextNode, NodeCollection
src/ingestion/structure_splitter.py # StructureSplitter 类

tests/test_clean_models.py
tests/test_cleaner_*.py
tests/test_layout_*.py
tests/test_splitter_*.py
tests/test_stage2_pipeline.py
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

---

# Task 1 — 创建 CleanedDocument 数据模型文件（含 CleanedPage）
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create CleanedDocument and CleanedPage Data Models

目标：
为数据清洗阶段定义输出数据结构 CleanedDocument 和中间结构 CleanedPage。

背景：
Stage 1 已经实现 ParsedDocument 和 Page。
Stage 2 的 cleaner.py 将接收 ParsedDocument，输出 CleanedDocument。

涉及文件：
src/ingestion/clean_models.py

需要定义的数据模型：
1. CleanedPage - 清洗后的单页数据
   - page_number: int
   - raw_text: str
   - cleaned_text: str
   - removed_chars: int (可选)

2. CleanedDocument - 清洗后的完整文档
   - file_path: str
   - file_type: str
   - pages: List[CleanedPage]
   - total_removed_chars: int (可选)

3. CleaningConfig - 清洗配置（可选）
   - normalize_whitespace: bool
   - remove_extra_newlines: bool
   - 等配置项

职责边界：
- 本任务只定义数据模型
- 不实现 cleaner 逻辑
- 不写测试代码

请输出：
1. 为什么需要这些模型
2. 数据结构设计
3. 字段说明
4. 模型在 Stage 2 中的上下游关系
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create CleanedDocument and CleanedPage Data Models

涉及文件：
src/ingestion/clean_models.py

要求：
1. 使用 dataclass
2. 使用类型标注
3. 添加模块级 docstring
4. 为每个类添加 docstring
5. 实现以下模型：
   - CleanedPage
   - CleanedDocument
   - CleaningConfig（可选）

约束：
- 不要修改 document_models.py
- 不要实现任何清洗函数
- 不要写测试代码

输出格式：
1. 新增文件完整代码
2. 简要说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test CleanedDocument and CleanedPage Data Models

涉及文件：
tests/test_clean_models.py

测试要求：
1. 可以成功创建 CleanedPage 实例
2. 可以成功创建 CleanedDocument 实例
3. file_path/file_type 正确保留
4. pages 列表正确保存
5. 字段类型正确

约束：
- 使用 pytest
- 不修改业务代码
- 不测试 cleaner.py

输出：
1. 测试计划
2. 完整测试代码
3. 说明覆盖内容
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review CleanedDocument and CleanedPage Data Models

审查范围：
- src/ingestion/clean_models.py
- tests/test_clean_models.py

检查内容：
1. 是否正确使用 dataclass
2. 是否有完整类型标注
3. 模型设计是否合理
4. 测试是否覆盖基本创建行为

输出格式：
## 审查报告
```

---

# Task 2 — 创建 TextCleaner 类骨架
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create TextCleaner Class Skeleton

目标：
创建 TextCleaner 类，为所有清洗规则提供容器。

涉及文件：
src/ingestion/cleaner.py

类设计：
- __init__(self, config: Optional[CleaningConfig] = None)
- clean_document(self, document: ParsedDocument) -> CleanedDocument
- 以及其他辅助方法（后续任务添加）

本任务范围：
- 只创建类骨架
- 实现 clean_document 最小版本（合并页面）
- 不实现具体清洗规则

请输出：
1. 类职责
2. 方法设计
3. 与数据模型的关系
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create TextCleaner Class Skeleton

涉及文件：
src/ingestion/cleaner.py

要求：
1. 创建 TextCleaner 类
2. 实现 __init__ 方法，接收可选的 CleaningConfig
3. 实现 clean_document 最小版本：
   - 将 parsed_doc.pages 中每页的 text 按顺序拼接
   - 使用两个换行符连接各页文本
   - 返回 CleanedDocument，包含单页或保持页结构
4. 添加完整的 docstring 和类型标注

约束：
- 不实现任何具体清洗规则
- 不修改其他文件
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明当前类行为
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test TextCleaner Class Skeleton

涉及文件：
tests/test_cleaner_basic.py

测试内容：
1. 可以创建 TextCleaner 实例
2. clean_document 接收 ParsedDocument 返回 CleanedDocument
3. 输出 text 为 pages 文本拼接结果
4. page 顺序保持不变
5. file_path 和 file_type 正确保留

约束：
- 只测试骨架行为
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
3. 覆盖说明
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review TextCleaner Class Skeleton

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_basic.py

检查内容：
1. 类设计是否合理
2. 是否为后续规则预留扩展点
3. 测试是否聚焦当前目标

输出格式：
## 审查报告
```

---

# Task 3 — 实现 normalize_line_breaks 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement normalize_line_breaks Method

目标：
实现换行符标准化方法，作为清洗的第一步。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 将所有换行符标准化为 \n
- 处理 \r\n 和 \r 的情况
- 将多个连续换行压缩为最多两个

本任务范围：
- 只实现 normalize_line_breaks
- 不修改 clean_document 主流程（后续任务集成）

请输出：
1. 方法职责
2. 输入输出示例
3. 边界情况
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement normalize_line_breaks Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   normalize_line_breaks(self, text: str) -> str
2. 规则：
   - text = text.replace('\r\n', '\n')
   - text = text.replace('\r', '\n')
   - 将 \n{3,} 替换为 \n\n（保留段落分隔）
3. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test normalize_line_breaks Method

涉及文件：
tests/test_cleaner_normalize_line_breaks.py

测试用例：
1. \r\n 转换为 \n
2. \r 转换为 \n
3. 连续3个以上换行压缩为2个
4. 混合换行符处理正确

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review normalize_line_breaks Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_normalize_line_breaks.py

检查内容：
1. 是否正确处理所有换行符类型
2. 压缩规则是否合理
3. 测试是否覆盖边界情况

输出格式：
## 审查报告
```

---

# Task 4 — 将 normalize_line_breaks 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate normalize_line_breaks into clean_document

目标：
将 normalize_line_breaks 作为 clean_document 的第一步清洗规则。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- TextCleaner 类已存在
- normalize_line_breaks 已实现

本任务范围：
- 只做集成
- 不新增其他规则

请输出：
1. 集成目的
2. 为什么先做换行标准化
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate normalize_line_breaks into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document 方法
2. 在合并页面文本后，立即调用 normalize_line_breaks
3. 后续步骤基于标准化后的文本处理

约束：
- 只接入此方法
- 不修改函数签名
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of normalize_line_breaks

涉及文件：
tests/test_cleaner_integration_line_breaks.py

测试内容：
1. 构造包含各种换行符的 ParsedDocument
2. 调用 clean_document
3. 验证换行符已标准化

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of normalize_line_breaks

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_line_breaks.py

检查内容：
1. 是否正确调用方法
2. 集成顺序是否合理
3. 测试是否验证集成结果

输出格式：
## 审查报告
```

---

# Task 5 — 实现 remove_page_headers 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement remove_page_headers Method

目标：
实现页眉删除方法，识别并删除跨页重复的页眉。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 识别在每个页面开头重复出现的行
- 删除这些页眉行
- 使用阈值控制敏感度

本任务范围：
- 只实现 remove_page_headers
- 不处理页脚

请输出：
1. 方法职责
2. 算法思路
3. 阈值参数说明
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement remove_page_headers Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   remove_page_headers(self, text: str, threshold: int = 2) -> str
2. 规则：
   - 将文本按行分割
   - 使用 Counter 统计每行出现次数
   - 出现次数 >= threshold 的行视为页眉候选
   - 删除这些行
3. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 算法说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test remove_page_headers Method

涉及文件：
tests/test_cleaner_remove_headers.py

测试用例：
1. 重复页眉被删除
2. 普通内容不受影响
3. 阈值参数生效
4. 空行处理正确

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review remove_page_headers Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_remove_headers.py

检查内容：
1. 算法是否正确
2. 阈值设计是否合理
3. 是否有误删风险

输出格式：
## 审查报告
```

---

# Task 6 — 将 remove_page_headers 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate remove_page_headers into clean_document

目标：
将 remove_page_headers 接入 clean_document，在换行标准化之后执行。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- normalize_line_breaks 已集成
- remove_page_headers 已实现

请输出：
1. 集成目的
2. 为什么页眉删除要在早期
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate remove_page_headers into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 在 normalize_line_breaks 之后调用 remove_page_headers
3. 使用默认 threshold=2

约束：
- 只集成此方法
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of remove_page_headers

涉及文件：
tests/test_cleaner_integration_headers.py

测试内容：
1. 构造包含重复页眉的 ParsedDocument
2. 调用 clean_document
3. 验证页眉被删除

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of remove_page_headers

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_headers.py

检查内容：
1. 集成顺序是否合理
2. 测试是否验证集成效果

输出格式：
## 审查报告
```

---

# Task 7 — 实现 remove_page_footers 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement remove_page_footers Method

目标：
实现页脚删除方法，识别并删除常见的页脚模式。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 识别页脚模式（Page 1/10, Copyright, 等）
- 删除匹配的行
- 使用预定义模式列表

本任务范围：
- 只实现 remove_page_footers
- 不处理页眉

请输出：
1. 方法职责
2. 页脚模式列表
3. 匹配策略
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement remove_page_footers Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加类属性：
   FOOTER_PATTERNS = [...]
2. 添加方法：
   remove_page_footers(self, text: str) -> str
3. 规则：
   - 按行分割
   - 对每行检查是否匹配任一页脚模式
   - 匹配则删除
4. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 模式列表说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test remove_page_footers Method

涉及文件：
tests/test_cleaner_remove_footers.py

测试用例：
1. "Page 1" 被删除
2. "Page 1/10" 被删除
3. "Copyright 2024" 被删除
4. 普通文本保留
5. 大小写不敏感

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review remove_page_footers Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_remove_footers.py

检查内容：
1. 模式是否覆盖常见页脚
2. 是否有误删风险
3. 测试是否覆盖边界

输出格式：
## 审查报告
```

---

# Task 8 — 将 remove_page_footers 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate remove_page_footers into clean_document

目标：
将 remove_page_footers 接入 clean_document，在页眉删除之后执行。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- remove_page_headers 已集成
- remove_page_footers 已实现

请输出：
1. 集成目的
2. 为什么页脚和页眉一起处理
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate remove_page_footers into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 在 remove_page_headers 之后调用 remove_page_footers

约束：
- 只集成此方法
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of remove_page_footers

涉及文件：
tests/test_cleaner_integration_footers.py

测试内容：
1. 构造包含页脚的 ParsedDocument
2. 调用 clean_document
3. 验证页脚被删除

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of remove_page_footers

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_footers.py

检查内容：
1. 集成顺序是否合理
2. 测试是否验证集成效果

输出格式：
## 审查报告
```

---

# Task 9 — 实现 remove_empty_lines 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement remove_empty_lines Method

目标：
实现空行删除方法，将多余空行压缩。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 删除只有空白字符的空行
- 将连续空行压缩为单个换行
- 保留正常文本行

本任务范围：
- 只实现 remove_empty_lines
- 不处理空格

请输出：
1. 方法职责
2. 输入输出示例
3. 边界情况
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement remove_empty_lines Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   remove_empty_lines(self, text: str) -> str
2. 规则：
   - 将 \n\s*\n+ 替换为 \n
   - 保留单空行作为段落分隔
3. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test remove_empty_lines Method

涉及文件：
tests/test_cleaner_remove_empty_lines.py

测试用例：
1. 连续多个空行压缩为一个换行
2. 只有空格的空行也视为空行
3. 普通单行文本不变
4. 前后空行处理正确

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review remove_empty_lines Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_remove_empty_lines.py

检查内容：
1. 规则是否准确
2. 是否误删正常换行
3. 测试是否覆盖边界

输出格式：
## 审查报告
```

---

# Task 10 — 将 remove_empty_lines 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate remove_empty_lines into clean_document

目标：
将 remove_empty_lines 接入 clean_document，在页脚删除之后执行。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- remove_page_footers 已集成
- remove_empty_lines 已实现

请输出：
1. 集成目的
2. 为什么空行压缩在页眉页脚之后
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate remove_empty_lines into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 在 remove_page_footers 之后调用 remove_empty_lines

约束：
- 只集成此方法
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of remove_empty_lines

涉及文件：
tests/test_cleaner_integration_empty_lines.py

测试内容：
1. 构造包含多空行的 ParsedDocument
2. 调用 clean_document
3. 验证空行已压缩

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of remove_empty_lines

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_empty_lines.py

检查内容：
1. 集成顺序是否合理
2. 测试是否验证集成效果

输出格式：
## 审查报告
```

---

# Task 11 — 实现 normalize_spaces 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement normalize_spaces Method

目标：
实现空格标准化方法，将多个连续空格压缩为单个。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 将连续多个空格压缩为一个空格
- 不破坏换行结构
- 逐行处理，避免跨行合并

本任务范围：
- 只实现 normalize_spaces
- 不处理其他空白字符

请输出：
1. 方法职责
2. 输入输出示例
3. 为什么需要逐行处理
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement normalize_spaces Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   normalize_spaces(self, text: str) -> str
2. 规则：
   - 按行分割
   - 对每行使用 re.sub(r"[ \t]+", " ", line)
   - 重新组合
3. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test normalize_spaces Method

涉及文件：
tests/test_cleaner_normalize_spaces.py

测试用例：
1. 多个连续空格压缩为一个
2. 换行符保留
3. 制表符也处理
4. 中英混合文本正确
5. 开头结尾空格处理

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review normalize_spaces Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_normalize_spaces.py

检查内容：
1. 是否只处理空格不破坏换行
2. 是否过度替换
3. 测试是否覆盖边界

输出格式：
## 审查报告
```

---

# Task 12 — 将 normalize_spaces 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate normalize_spaces into clean_document

目标：
将 normalize_spaces 接入 clean_document，在空行删除之后执行。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- remove_empty_lines 已集成
- normalize_spaces 已实现

请输出：
1. 集成目的
2. 为什么空格标准化在空行之后
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate normalize_spaces into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 在 remove_empty_lines 之后调用 normalize_spaces

约束：
- 只集成此方法
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of normalize_spaces

涉及文件：
tests/test_cleaner_integration_spaces.py

测试内容：
1. 构造包含多空格的 ParsedDocument
2. 调用 clean_document
3. 验证空格已标准化
4. 验证换行保留

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of normalize_spaces

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_spaces.py

检查内容：
1. 集成顺序是否合理
2. 测试是否验证集成效果

输出格式：
## 审查报告
```

---

# Task 13 — 实现 normalize_punctuation 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement normalize_punctuation Method

目标：
实现标点统一方法，统一中英文标点。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 统一冒号：":" → "："
- 统一逗号："," → "，"
- 统一分号：";" → "；"
- 为后续枚举识别做准备

本任务范围：
- 只实现 normalize_punctuation
- 只处理基本标点

请输出：
1. 方法职责
2. 标点映射关系
3. 为什么在枚举合并前做
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement normalize_punctuation Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   normalize_punctuation(self, text: str) -> str
2. 规则：
   - text = text.replace(":", "：")
   - text = text.replace(",", "，")
   - text = text.replace(";", "；")
3. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 映射说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test normalize_punctuation Method

涉及文件：
tests/test_cleaner_normalize_punctuation.py

测试用例：
1. ":" 转换为 "："
2. "," 转换为 "，"
3. ";" 转换为 "；"
4. 混合标点处理正确
5. 已有中文标点不变

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review normalize_punctuation Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_normalize_punctuation.py

检查内容：
1. 映射是否正确
2. 是否有过度替换风险
3. 测试是否覆盖

输出格式：
## 审查报告
```

---

# Task 14 — 将 normalize_punctuation 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate normalize_punctuation into clean_document

目标：
将 normalize_punctuation 接入 clean_document，在空格标准化之后执行。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- normalize_spaces 已集成
- normalize_punctuation 已实现

请输出：
1. 集成目的
2. 为什么标点统一在空格之后
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate normalize_punctuation into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 在 normalize_spaces 之后调用 normalize_punctuation

约束：
- 只集成此方法
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of normalize_punctuation

涉及文件：
tests/test_cleaner_integration_punctuation.py

测试内容：
1. 构造包含英文标点的 ParsedDocument
2. 调用 clean_document
3. 验证标点已统一

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of normalize_punctuation

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_punctuation.py

检查内容：
1. 集成顺序是否合理
2. 测试是否验证集成效果

输出格式：
## 审查报告
```

---

# Task 15 — 实现 merge_broken_lines 方法骨架
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement merge_broken_lines Method Skeleton

目标：
实现断裂行合并方法的骨架，为后续规则做准备。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 当前版本直接返回原文本
- 为后续合并规则提供扩展点
- 处理跨行断裂的文本

本任务范围：
- 只实现骨架
- 不实现具体合并逻辑

请输出：
1. 方法职责
2. 后续要解决的问题
3. 当前骨架设计
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement merge_broken_lines Method Skeleton

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   merge_broken_lines(self, text: str) -> str
2. 当前版本直接返回 text
3. 添加 docstring，说明后续用于修复断裂文本
4. 添加类型标注

约束：
- 不实现具体合并逻辑
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明当前行为
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test merge_broken_lines Method Skeleton

涉及文件：
tests/test_cleaner_merge_broken_lines_skeleton.py

测试内容：
1. 输入任意字符串
2. 输出与输入一致
3. 函数可调用

约束：
- 只测试骨架行为
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review merge_broken_lines Method Skeleton

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_merge_broken_lines_skeleton.py

检查内容：
1. 方法命名是否合理
2. docstring 是否明确当前是骨架
3. 是否避免过早实现复杂逻辑

输出格式：
## 审查报告
```

---

# Task 16 — 实现 merge_enum_lines 方法（枚举断裂修复）
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement merge_enum_lines Method

目标：
实现枚举断裂行修复方法，处理 "1：\n低危" 这类情况。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 识别 "数字+冒号" 独占一行的模式
- 与下一行非空文本合并
- 支持多种枚举标记

本任务范围：
- 只实现 merge_enum_lines
- 处理数字枚举、字母枚举、中文数字枚举
- 不处理复杂情况

请输出：
1. 方法职责
2. 支持的枚举模式
3. 合并策略
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement merge_enum_lines Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加方法：
   merge_enum_lines(self, text: str) -> str
2. 规则：
   - 定义枚举模式列表
   - 遍历行，检查是否是枚举标记行
   - 如果是且下一行存在且非空，则合并
3. 支持的枚举模式：
   - r'^\d+[：:]$'  # 1：
   - r'^[a-zA-Z][.)]$'  # a.
   - r'^[一二三四五六七八九十]+[、．.]$'  # 一、
4. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 merge_broken_lines
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test merge_enum_lines Method

涉及文件：
tests/test_cleaner_merge_enum_lines.py

测试用例：
1. "1：\n低危" → "1：低危"
2. "a.\n低危" → "a.低危"
3. "一、\n低危" → "一、低危"
4. 普通文本不应被修改
5. 空下一行不应合并

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review merge_enum_lines Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_merge_enum_lines.py

检查内容：
1. 是否支持多种枚举模式
2. 是否存在误合并风险
3. 测试是否覆盖成功与失败路径

输出格式：
## 审查报告
```

---

# Task 17 — 将 merge_broken_lines 和 merge_enum_lines 接入 clean_document
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate merge_broken_lines and merge_enum_lines into clean_document

目标：
将两个断裂行合并方法接入 clean_document，在标点统一之后执行。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- normalize_punctuation 已集成
- merge_broken_lines 和 merge_enum_lines 已实现

请输出：
1. 集成目的
2. 为什么先做普通合并再做枚举合并
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate merge_broken_lines and merge_enum_lines into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 在 normalize_punctuation 之后调用 merge_broken_lines
3. 然后调用 merge_enum_lines

约束：
- 只集成这两个方法
- 保持当前顺序
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明执行顺序
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Integration of merge_broken_lines and merge_enum_lines

涉及文件：
tests/test_cleaner_integration_merge_lines.py

测试内容：
1. 构造包含 "1：\n低危" 的 ParsedDocument
2. 调用 clean_document
3. 验证输出为 "1：低危"
4. 其他普通文本保持不变

约束：
- 只测试集成效果
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Integration of merge_broken_lines and merge_enum_lines

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_integration_merge_lines.py

检查内容：
1. 执行顺序是否合理
2. 与前面规则是否兼容
3. 测试是否聚焦当前目标

输出格式：
## 审查报告
```

---

# Task 18 — 实现 remove_noise_symbols 方法
## Planner Agent Prompt
```plain
请遵守 AGENDS.md。

你是 Planner Agent。

当前任务：
Implement remove_noise_symbols Method

目标：
实现噪声符号删除方法，清理 PDF 提取产生的特殊符号。

涉及文件：
src/ingestion/cleaner.py

目标行为：
- 删除常见的项目符号（•、▪、·等）
- 删除行首的独立符号
- 最后执行，避免干扰其他规则

本任务范围：
- 只实现 remove_noise_symbols
- 不处理其他噪声

请输出：
1. 方法职责
2. 噪声符号列表
3. 为什么最后执行
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement remove_noise_symbols Method

涉及文件：
src/ingestion/cleaner.py

要求：
1. 在 TextCleaner 类中添加类属性：
   NOISE_SYMBOLS = ["•", "▪", "·", "●", "○", "◦", "►", "▸", "", ""]
2. 添加方法：
   remove_noise_symbols(self, text: str) -> str
3. 规则：
   - 遍历删除所有噪声符号
   - 删除行首的独立符号
4. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 clean_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 符号列表说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test remove_noise_symbols Method

涉及文件：
tests/test_cleaner_remove_noise.py

测试用例：
1. "• 列表项" → " 列表项"
2. "▪ 项目符号" → " 项目符号"
3. 多个符号同时删除
4. 普通文本不变

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review remove_noise_symbols Method

审查范围：
- src/ingestion/cleaner.py 中的方法
- tests/test_cleaner_remove_noise.py

检查内容：
1. 符号列表是否全面
2. 是否有误删风险
3. 测试是否覆盖

输出格式：
## 审查报告
```

---

# Task 19 — 将 remove_noise_symbols 接入 clean_document（完成清洗管道）
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate remove_noise_symbols into clean_document

目标：
将 remove_noise_symbols 作为最后一步接入 clean_document，完成完整清洗管道。

涉及文件：
src/ingestion/cleaner.py

当前条件：
- 所有清洗方法都已实现
- 需要确定最终执行顺序

请输出：
1. 集成目的
2. 完整的清洗管道顺序
3. 为什么噪声最后删除
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate remove_noise_symbols into clean_document

涉及文件：
src/ingestion/cleaner.py

要求：
1. 修改 clean_document
2. 完整的清洗顺序：
   - merge_pages
   - normalize_line_breaks
   - remove_page_headers
   - remove_page_footers
   - remove_empty_lines
   - normalize_spaces
   - normalize_punctuation
   - merge_broken_lines
   - merge_enum_lines
   - remove_noise_symbols
3. 最后将文本分页保存到 CleanedDocument

约束：
- 只集成此方法
- 保持现有顺序
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明完整管道流程
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Complete Cleaner Pipeline

涉及文件：
tests/test_cleaner_complete_pipeline.py

测试内容：
1. 构造包含各种问题的 ParsedDocument
2. 调用 clean_document
3. 验证所有问题都被修复
4. 验证分页正确

约束：
- 测试完整管道
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Complete Cleaner Pipeline

审查范围：
- src/ingestion/cleaner.py
- tests/test_cleaner_complete_pipeline.py

检查内容：
1. 管道顺序是否合理
2. 是否所有规则都正确集成
3. 测试是否覆盖完整流程

输出格式：
## 审查报告
```

---

# Task 20 — 创建 Layout 相关数据模型
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create Layout Data Models

目标：
为布局分析阶段定义数据结构：LayoutBlockType, LayoutBlock, LayoutPage, LayoutDocument。

涉及文件：
src/ingestion/layout_models.py

需要定义的数据模型：
1. LayoutBlockType (Enum) - 块类型
   - TITLE, PARAGRAPH, LIST, TABLE, UNKNOWN

2. LayoutBlock - 单个布局块
   - block_type: LayoutBlockType
   - text: str
   - page_number: int
   - block_id: str
   - metadata: dict

3. LayoutPage - 布局页面
   - page_number: int
   - blocks: List[LayoutBlock]

4. LayoutDocument - 布局文档
   - file_path: str
   - file_type: str
   - pages: List[LayoutPage]

本任务范围：
- 只定义数据模型
- 不实现 analyzer 逻辑

请输出：
1. 各模型设计
2. 字段用途
3. 模型间关系
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create Layout Data Models

涉及文件：
src/ingestion/layout_models.py

要求：
1. 使用 Enum 定义 LayoutBlockType
2. 使用 dataclass 定义 LayoutBlock
3. 使用 dataclass 定义 LayoutPage
4. 使用 dataclass 定义 LayoutDocument
5. 添加完整的 docstring 和类型标注

约束：
- 不实现 analyzer 逻辑
- 不写测试代码

输出：
1. 新增文件完整代码
2. 简要说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Layout Data Models

涉及文件：
tests/test_layout_models.py

测试内容：
1. 可以创建 LayoutBlock 实例
2. 可以创建 LayoutPage 实例
3. 可以创建 LayoutDocument 实例
4. 字段类型正确
5. Enum 值正确

约束：
- 只测试模型
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Layout Data Models

审查范围：
- src/ingestion/layout_models.py
- tests/test_layout_models.py

检查内容：
1. 模型设计是否合理
2. 字段是否满足需求
3. 测试是否覆盖基本行为

输出格式：
## 审查报告
```

---

# Task 21 — 创建 LayoutAnalyzer 类骨架
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create LayoutAnalyzer Class Skeleton

目标：
创建 LayoutAnalyzer 类，为布局分析提供容器。

涉及文件：
src/ingestion/layout_analyzer.py

类设计：
- __init__(self)
- analyze(self, cleaned_doc: CleanedDocument) -> LayoutDocument
- 以及其他检测方法（后续添加）

本任务范围：
- 只创建类骨架
- 实现 analyze 最小版本（按行切分，全部分为 paragraph）

请输出：
1. 类职责
2. 方法设计
3. 与数据模型的关系
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create LayoutAnalyzer Class Skeleton

涉及文件：
src/ingestion/layout_analyzer.py

要求：
1. 创建 LayoutAnalyzer 类
2. 实现 analyze 最小版本：
   - 遍历 cleaned_doc.pages
   - 对每页文本按行分割
   - 每行生成一个 LayoutBlock，type=PARAGRAPH
   - 生成 block_id
   - 组装 LayoutPage 和 LayoutDocument
3. 添加完整的 docstring 和类型标注

约束：
- 不实现任何检测规则
- 不修改其他文件
- 不写测试代码

输出：
1. 新增文件完整代码
2. 说明当前类行为
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test LayoutAnalyzer Class Skeleton

涉及文件：
tests/test_layout_analyzer_basic.py

测试内容：
1. 可以创建 LayoutAnalyzer 实例
2. analyze 接收 CleanedDocument 返回 LayoutDocument
3. 每行生成一个 block
4. 所有 block.type 为 PARAGRAPH
5. block_id 唯一且格式正确

约束：
- 只测试骨架行为
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review LayoutAnalyzer Class Skeleton

审查范围：
- src/ingestion/layout_analyzer.py
- tests/test_layout_analyzer_basic.py

检查内容：
1. 类设计是否合理
2. 是否为后续规则预留扩展点
3. 测试是否聚焦当前目标

输出格式：
## 审查报告
```

---

# Task 22 — 实现表格检测规则
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement Table Detection Rule

目标：
实现表格检测方法，识别包含竖线的行。

涉及文件：
src/ingestion/layout_analyzer.py

目标行为：
- 检测行中是否包含 "|"
- 后续可扩展为多行表格识别
- 优先级最高

本任务范围：
- 只实现 detect_table
- 不修改 analyze 主流程（后续集成）

请输出：
1. 方法职责
2. 检测规则
3. 局限性说明
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Table Detection Rule

涉及文件：
src/ingestion/layout_analyzer.py

要求：
1. 在 LayoutAnalyzer 类中添加类属性：
   TABLE_PATTERNS = [r"\|.+\|", ...]
2. 添加方法：
   _is_table_line(self, line: str, all_lines: list, idx: int) -> bool
3. 最小规则：包含 "|" 即视为表格
4. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 analyze
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Table Detection Rule

涉及文件：
tests/test_layout_detect_table.py

测试用例：
1. "字段|类型|说明" → True
2. "1|低危" → True
3. "风险等级" → False
4. "1：低危" → False

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Table Detection Rule

审查范围：
- src/ingestion/layout_analyzer.py 中的方法
- tests/test_layout_detect_table.py

检查内容：
1. 规则是否正确
2. 是否足够简单
3. 测试是否覆盖正负样本

输出格式：
## 审查报告
```

---

# Task 23 — 实现列表检测规则
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement List Detection Rule

目标：
实现列表检测方法，识别枚举项和项目符号。

涉及文件：
src/ingestion/layout_analyzer.py

目标行为：
- 检测数字枚举：1.、1:、1、
- 检测字母枚举：a.、a)
- 检测项目符号：-、•、*
- 优先级次于表格

本任务范围：
- 只实现 detect_list
- 不修改 analyze 主流程

请输出：
1. 方法职责
2. 支持的列表模式
3. 优先级说明
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement List Detection Rule

涉及文件：
src/ingestion/layout_analyzer.py

要求：
1. 在 LayoutAnalyzer 类中添加类属性：
   LIST_ITEM_PATTERNS = [...]
2. 添加方法：
   _is_list_item(self, line: str) -> bool
3. 支持的列表模式：
   - r'^\s*\d+[.:：、）)]\s+\S'
   - r'^\s*[a-zA-Z][.:：、）)]\s+\S'
   - r'^\s*[•●▪－—]\s+\S'
4. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 analyze
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test List Detection Rule

涉及文件：
tests/test_layout_detect_list.py

测试用例：
1. "1：低危" → True
2. "a. 选项" → True
3. "- 列表项" → True
4. "风险等级" → False
5. "字段|类型" → False

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review List Detection Rule

审查范围：
- src/ingestion/layout_analyzer.py 中的方法
- tests/test_layout_detect_list.py

检查内容：
1. 是否覆盖主要列表模式
2. 是否有误判风险
3. 测试是否覆盖正负样本

输出格式：
## 审查报告
```

---

# Task 24 — 实现标题检测规则
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement Title Detection Rule

目标：
实现标题检测方法，识别章节标题。

涉及文件：
src/ingestion/layout_analyzer.py

目标行为：
- 检测章节模式：第一章、1.1、一、
- 检测短行且前后有空行的情况
- 优先级次于表格和列表

本任务范围：
- 只实现 detect_title
- 不修改 analyze 主流程

请输出：
1. 方法职责
2. 标题模式
3. 上下文感知策略
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Title Detection Rule

涉及文件：
src/ingestion/layout_analyzer.py

要求：
1. 在 LayoutAnalyzer 类中添加类属性：
   TITLE_PATTERNS = [...]
2. 添加方法：
   _is_title_line(self, line: str, all_lines: list, idx: int) -> bool
3. 规则：
   - 匹配 TITLE_PATTERNS
   - 或短行（<50字符）且前后有空行
4. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 analyze
- 不写测试代码

输出：
1. 修改文件完整代码
2. 规则说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Title Detection Rule

涉及文件：
tests/test_layout_detect_title.py

测试用例：
1. "第一章" → True
2. "1.1 概述" → True
3. "风险等级" → True（短行）
4. "1：低危" → False
5. "字段|类型" → False

约束：
- 只测试此方法
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Title Detection Rule

审查范围：
- src/ingestion/layout_analyzer.py 中的方法
- tests/test_layout_detect_title.py

检查内容：
1. 规则是否合理
2. 上下文感知是否正确
3. 测试是否覆盖主要情况

输出格式：
## 审查报告
```

---

# Task 25 — 将所有检测规则集成到 analyze 方法
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Integrate All Detection Rules into analyze Method

目标：
将所有检测规则集成到 analyze 方法，实现完整的布局分析。

涉及文件：
src/ingestion/layout_analyzer.py

当前条件：
- 所有检测方法已实现
- 需要确定分类优先级

请输出：
1. 集成目的
2. 分类优先级顺序
3. 完整分析流程
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Integrate All Detection Rules into analyze Method

涉及文件：
src/ingestion/layout_analyzer.py

要求：
1. 修改 analyze 方法
2. 对每行按优先级检测：
   - 先 _is_table_line
   - 再 _is_list_item
   - 再 _is_title_line
   - 否则 PARAGRAPH
3. 使用 LayoutBlockType 设置正确的 type
4. 生成唯一的 block_id

约束：
- 只集成现有方法
- 不新增检测规则
- 不写测试代码

输出：
1. 修改文件完整代码
2. 说明分类优先级
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Complete Layout Analyzer

涉及文件：
tests/test_layout_analyzer_complete.py

测试内容：
1. 混合包含表格、列表、标题、段落的文档
2. analyze 后所有块类型正确
3. block_id 唯一
4. 分页正确

约束：
- 测试完整分析器
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Complete Layout Analyzer

审查范围：
- src/ingestion/layout_analyzer.py
- tests/test_layout_analyzer_complete.py

检查内容：
1. 分类优先级是否合理
2. 所有规则是否正确集成
3. 测试是否覆盖混合场景

输出格式：
## 审查报告
```

---

# Task 26 — 创建 TextNode 和 NodeCollection 数据模型
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create Node Data Models

目标：
为结构切分阶段定义数据结构：TextNode 和 NodeCollection。

涉及文件：
src/ingestion/node_models.py

需要定义的数据模型：
1. TextNode - 文本节点
   - node_id: str
   - text: str
   - metadata: dict
   - file_path: Optional[str]
   - file_type: Optional[str]
   - page_number: Optional[int]
   - parent_id: Optional[str]
   - child_ids: List[str]
   - embedding: Optional[List[float]]（预留）

2. NodeCollection - 节点集合
   - nodes: List[TextNode]
   - file_path: Optional[str]
   - file_type: Optional[str]
   - total_nodes: int
   - total_chars: int

本任务范围：
- 只定义数据模型
- 不实现 splitter 逻辑

请输出：
1. 各模型设计
2. 字段用途
3. 为后续 RAG 做的预留
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create Node Data Models

涉及文件：
src/ingestion/node_models.py

要求：
1. 使用 dataclass 定义 TextNode
2. 使用 dataclass 定义 NodeCollection
3. 添加 __post_init__ 自动计算统计信息
4. 添加完整的 docstring 和类型标注

约束：
- 不实现 splitter 逻辑
- 不写测试代码

输出：
1. 新增文件完整代码
2. 简要说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Node Data Models

涉及文件：
tests/test_node_models.py

测试内容：
1. 可以创建 TextNode 实例
2. 可以创建 NodeCollection 实例
3. 字段类型正确
4. __post_init__ 正确计算统计信息

约束：
- 只测试模型
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Node Data Models

审查范围：
- src/ingestion/node_models.py
- tests/test_node_models.py

检查内容：
1. 模型设计是否合理
2. 是否为 RAG 预留必要字段
3. 测试是否覆盖基本行为

输出格式：
## 审查报告
```

---

# Task 27 — 创建 StructureSplitter 类骨架
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Create StructureSplitter Class Skeleton

目标：
创建 StructureSplitter 类，负责将布局块切分为文本节点。

涉及文件：
src/ingestion/structure_splitter.py

类设计：
- __init__(self, chunk_size, chunk_overlap, min_chunk_size)
- split_document(self, document: LayoutDocument) -> NodeCollection
- split_page(self, layout_page: LayoutPage) -> List[TextNode]
- generate_node_id(self, text, page_number, index) -> str
- split_text(self, text) -> List[str]

本任务范围：
- 只创建类骨架
- 实现最小版本：一个 LayoutBlock 生成一个 TextNode
- 不实现分块逻辑

请输出：
1. 类职责
2. 方法设计
3. 与数据模型的关系
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Create StructureSplitter Class Skeleton

涉及文件：
src/ingestion/structure_splitter.py

要求：
1. 创建 StructureSplitter 类
2. 实现 __init__ 接收分块参数
3. 实现 generate_node_id 使用哈希生成唯一 ID
4. 实现 split_document 最小版本：
   - 遍历每个 page
   - 每个 block 生成一个 TextNode
   - 使用 generate_node_id
   - 组装 NodeCollection
5. 添加完整的 docstring 和类型标注

约束：
- 不实现 split_text 分块逻辑
- 不写测试代码

输出：
1. 新增文件完整代码
2. 说明当前类行为
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test StructureSplitter Class Skeleton

涉及文件：
tests/test_structure_splitter_basic.py

测试内容：
1. 可以创建 StructureSplitter 实例
2. split_document 接收 LayoutDocument 返回 NodeCollection
3. 每个 LayoutBlock 生成一个 TextNode
4. node_id 唯一且格式正确
5. 元数据正确传递

约束：
- 只测试骨架行为
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review StructureSplitter Class Skeleton

审查范围：
- src/ingestion/structure_splitter.py
- tests/test_structure_splitter_basic.py

检查内容：
1. 类设计是否合理
2. node_id 生成策略是否合理
3. 是否为分块逻辑预留扩展点

输出格式：
## 审查报告
```

---

# Task 28 — 实现文本分块逻辑
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement Text Chunking Logic

目标：
实现 split_text 方法，将长文本切分为有重叠的块。

涉及文件：
src/ingestion/structure_splitter.py

目标行为：
- 如果文本长度 <= chunk_size，返回单块
- 否则按 chunk_size 切分
- 在换行或空格处切分，避免断词
- 支持 chunk_overlap

本任务范围：
- 只实现 split_text
- 不修改 split_document 主流程（后续集成）

请输出：
1. 方法职责
2. 切分策略
3. 边界情况处理
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Text Chunking Logic

涉及文件：
src/ingestion/structure_splitter.py

要求：
1. 在 StructureSplitter 类中实现 split_text(self, text: str) -> List[str]
2. 规则：
   - 如果 len(text) <= chunk_size，返回 [text]
   - 否则在 chunk_size 范围内寻找换行或空格作为断点
   - 如果找不到合适断点，在 chunk_size 处切分
   - 支持 chunk_overlap
3. 添加 docstring 和类型标注

约束：
- 只实现此方法
- 不修改 split_document
- 不写测试代码

输出：
1. 修改文件完整代码
2. 算法说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Text Chunking Logic

涉及文件：
tests/test_structure_splitter_chunking.py

测试用例：
1. 短文本不切分
2. 长文本正确切分
3. 在换行处切分
4. 在空格处切分
5. 重叠部分正确
6. 边界情况处理

约束：
- 只测试 split_text
- 使用 pytest

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Text Chunking Logic

审查范围：
- src/ingestion/structure_splitter.py 中的方法
- tests/test_structure_splitter_chunking.py

检查内容：
1. 切分策略是否合理
2. 是否避免在单词中间切分
3. 重叠计算是否正确
4. 测试是否覆盖边界

输出格式：
## 审查报告
```

---

# Task 29 — 实现结构感知的分块逻辑
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Implement Structure-Aware Chunking

目标：
增强 split_page 方法，根据布局类型智能切分。

涉及文件：
src/ingestion/structure_splitter.py

目标行为：
- 遇到标题时，开始新章节
- 将同一章节的内容合并后切分
- 保持文档的层级结构

本任务范围：
- 只修改 split_page
- 使用已实现的 split_text
- 不改变其他方法

请输出：
1. 设计思路
2. 结构感知策略
3. 与 LayoutBlock 的配合
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Structure-Aware Chunking

涉及文件：
src/ingestion/structure_splitter.py

要求：
1. 修改 split_page 方法
2. 遍历 blocks：
   - 如果 block_type 是 TITLE，将之前积累的文本切分并保存
   - 开始新章节，当前文本 = block.text
   - 否则，将 block.text 追加到当前文本
3. 最后处理剩余文本
4. 在 metadata 中记录 block_type

约束：
- 使用已实现的 split_text
- 不修改其他方法
- 不写测试代码

输出：
1. 修改文件完整代码
2. 算法说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Test Structure-Aware Chunking

涉及文件：
tests/test_structure_splitter_structured.py

测试内容：
1. 标题开始新章节
2. 同一章节内容合并
3. 不同类型 block 正确分组
4. metadata 正确记录
5. 长章节正确切分

约束：
- 使用 pytest
- 只测试结构感知逻辑

输出：
1. 测试计划
2. 完整测试代码
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Structure-Aware Chunking

审查范围：
- src/ingestion/structure_splitter.py
- tests/test_structure_splitter_structured.py

检查内容：
1. 结构感知逻辑是否正确
2. 是否保持文档层级
3. 与 split_text 配合是否良好
4. 测试是否覆盖主要场景

输出格式：
## 审查报告
```

---

# Task 30 — Stage 2 端到端集成测试
## Planner Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Planner Agent。

当前任务：
Design Stage 2 End-to-End Test

目标：
为 Stage 2 设计端到端测试，验证完整流程。

链路：
ParsedDocument
→ TextCleaner.clean_document
→ LayoutAnalyzer.analyze
→ StructureSplitter.split_document
→ NodeCollection

涉及文件：
tests/test_stage2_pipeline.py

本任务范围：
- 只测试 Stage 2
- 不涉及后续阶段
- 使用构造的 ParsedDocument

请输出：
1. 测试目标
2. 应覆盖的关键行为
3. 测试用例设计
```

## Coder Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Coder Agent。

当前任务：
Implement Stage 2 End-to-End Test

涉及文件：
tests/test_stage2_pipeline.py

要求：
1. 构造包含各种元素的 ParsedDocument
2. 调用完整管道：
   - cleaner = TextCleaner()
   - cleaned = cleaner.clean_document(parsed)
   - analyzer = LayoutAnalyzer()
   - layout = analyzer.analyze(cleaned)
   - splitter = StructureSplitter()
   - nodes = splitter.split_document(layout)
3. 验证：
   - 输出为 NodeCollection
   - 节点非空
   - 节点 text 非空
   - 节点包含元数据
   - 统计信息正确

约束：
- 只实现测试文件
- 不修改业务代码
- 使用 pytest

输出：
1. 新增文件完整代码
2. 测试说明
```

## Tester Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Tester Agent。

当前任务：
Run and Strengthen Stage 2 End-to-End Test

涉及文件：
tests/test_stage2_pipeline.py

任务：
1. 运行端到端测试
2. 补充必要断言
3. 覆盖以下关键行为：
   - 清洗层修复文本问题
   - 布局层正确识别块类型
   - 切分层正确生成节点
   - 元数据完整传递
4. 添加多页文档测试
5. 添加边界情况测试

约束：
- 不修改业务代码
- 使用 pytest

输出：
1. 增强后的测试代码
2. 测试运行结果说明
```

## Reviewer Agent Prompt
```plain
请遵守 AGENTS.md。

你是 Reviewer Agent。

当前任务：
Review Stage 2 End-to-End Test

审查范围：
- tests/test_stage2_pipeline.py
- 必要时参考业务代码

检查内容：
1. 是否覆盖 Stage 2 主链路
2. 是否验证关键中间结果
3. 测试是否过于依赖实现细节
4. 是否遗漏关键断言
5. 是否保持与后续阶段解耦

输出格式：
## 审查报告

### 严重问题
- ...

### 警告
- ...

### 优化建议
- ...
```

---

# Stage 2 任务完成检查清单
## Cleaner 模块
- [ ] Task 1: CleanedDocument/CleanedPage 模型
- [ ] Task 2: TextCleaner 类骨架
- [ ] Task 3: normalize_line_breaks
- [ ] Task 4: 集成 normalize_line_breaks
- [ ] Task 5: remove_page_headers
- [ ] Task 6: 集成 remove_page_headers
- [ ] Task 7: remove_page_footers
- [ ] Task 8: 集成 remove_page_footers
- [ ] Task 9: remove_empty_lines
- [ ] Task 10: 集成 remove_empty_lines
- [ ] Task 11: normalize_spaces
- [ ] Task 12: 集成 normalize_spaces
- [ ] Task 13: normalize_punctuation
- [ ] Task 14: 集成 normalize_punctuation
- [ ] Task 15: merge_broken_lines 骨架
- [ ] Task 16: merge_enum_lines
- [ ] Task 17: 集成合并方法
- [ ] Task 18: remove_noise_symbols
- [ ] Task 19: 完成清洗管道

## Layout 模块
- [ ] Task 20: Layout 数据模型
- [ ] Task 21: LayoutAnalyzer 类骨架
- [ ] Task 22: 表格检测规则
- [ ] Task 23: 列表检测规则
- [ ] Task 24: 标题检测规则
- [ ] Task 25: 集成所有检测规则

## Splitter 模块
- [ ] Task 26: Node 数据模型
- [ ] Task 27: StructureSplitter 类骨架
- [ ] Task 28: 文本分块逻辑
- [ ] Task 29: 结构感知分块

## 集成测试
- [ ] Task 30: Stage 2 端到端测试

---

这个重构版本基于你代码的实际顺序，主要改动：

1. **清洗层顺序**：按照你代码的实际顺序（normalize_line_breaks → remove_headers → remove_footers → remove_empty_lines → normalize_spaces → normalize_punctuation → merge_broken_lines → merge_enum_lines → remove_noise_symbols）
2. **模型文件独立**：将 Layout 模型和 Node 模型分别放在独立任务中
3. **更细粒度的集成任务**：每个方法实现后立即集成，避免积压
4. **完整的端到端测试**：最后统一测试整个 Stage 2

需要我继续提供 Stage 3（Enum Detector）的任务拆分吗？

