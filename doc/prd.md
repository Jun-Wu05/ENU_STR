下面给你一份 **加入“数据清洗层”的完整生产级 PRD（最终版）**。  
这份 PRD 目标是让 **研发可以直接按模块实现**，并且每一层都有明确的 **输入 / 输出数据结构**。

系统目标：

```latex
自动从技术文档（PDF / Word）中抽取枚举字段，并输出结构化 JSON。
```

---

# 一、项目名称
**Enum Extraction System（技术文档枚举抽取系统）**

---

# 二、项目目标
自动从技术文档中识别并抽取 **枚举字段（Enum Fields）**。

示例输入：

```plain
风险等级：
1：低危
2：中危
3：高危
```

系统输出：

```json
{
  "field": "risk_level",
  "mapping": {
    "1": "低危",
    "2": "中危",
    "3": "高危"
  }
}
```

---

# 三、系统核心能力
系统必须具备以下能力：

```latex
1 文档解析
2 数据清洗
3 文档结构识别
4 文档结构切分
5 枚举候选检测
6 LLM语义抽取
7 Schema校验
8 JSON输出
```

---

# 四、整体系统架构
系统采用 **Pipeline OCR + LLM Extraction 架构**。

完整流程：

```latex
Raw Document
↓
Document Parser
↓
Data Cleaner
↓
Layout Analyzer
↓
Structure Splitter
↓
Enum Candidate Detector
↓
LLM Extraction
↓
Schema Validator
↓
JSON Output
```

---

# 五、数据流设计
系统每一层必须产生 **新的数据结构**。

完整数据流：

```latex
RawDocument
↓
ParsedDocument
↓
CleanDocument
↓
LayoutBlock[]
↓
DocumentNode[]
↓
EnumCandidate[]
↓
EnumExtraction
↓
ValidatedEnum
↓
JSON
```

---

# 六、数据结构定义
## 1 RawDocument
输入层。

结构：

```python
RawDocument {
    file_path: str
    file_type: str
}
```

来源：

```plain
PDF
Word
```

---

# 七、Document Parser
模块：

```plain
loader.py
```

职责：

```plain
解析文档
```

技术栈：

+ PyMuPDF
+ LlamaIndex Reader

输入：

```plain
RawDocument
```

输出：

```python
ParsedDocument {
    text: str
    pages: List[Page]
}
```

Page结构：

```python
Page {
    page_number: int
    text: str
}
```

---

# 八、Data Cleaner（数据清洗）
模块：

```plain
cleaner.py
```

职责：

```plain
修复文档解析后的文本结构问题
```

需要处理的问题：

### 1 换行污染
例如：

```plain
1：
低危
```

清洗后：

```plain
1：低危
```

---

### 2 多空行
例如：

```plain
风险等级


1：低危
```

清洗为：

```plain
风险等级
1：低危
```

---

### 3 跨页枚举
例如：

```plain
3：
高危
```

修复为：

```plain
3：高危
```

---

### 4 OCR错误字符
例如：

```plain
l：低危
```

修复为：

```plain
1：低危
```

---

输入：

```plain
ParsedDocument
```

输出：

```python
CleanDocument {
    text: str
}
```

---

# 九、Layout Analyzer
模块：

```plain
layout_analyzer.py
```

职责：

```plain
识别文档结构
```

识别内容：

```plain
标题
段落
表格
列表
```

输入：

```plain
CleanDocument
```

输出：

```python
LayoutBlock {
    type: str
    text: str
    page: int
}
```

type可能值：

```plain
title
paragraph
list
table
```

示例：

```json
{
 "type": "list",
 "text": "1：低危"
}
```

---

# 十、Structure Splitter
模块：

```plain
structure_splitter.py
```

职责：

```plain
按结构切分文档
```

切分原则：

```plain
section
table
list
```

输入：

```plain
LayoutBlock[]
```

输出：

```python
DocumentNode {
    id: str
    text: str
    block_type: str
    page: int
}
```

示例：

```json
{
 "id": "node_12",
 "text": "风险等级：1：低危 2：中危 3：高危",
 "block_type": "list"
}
```

---

# 十一、Enum Candidate Detector
模块：

```plain
enum_detector.py
```

职责：

```plain
识别枚举候选文本
```

输入：

```plain
DocumentNode[]
```

输出：

```python
EnumCandidate {
    node_id: str
    text: str
}
```

---

检测规则：

### 规则1 数字枚举
```plain
1: high
2: medium
3: low
```

正则：

```plain
^\d+[:：]
```

---

### 规则2 KeyValue枚举
```plain
success: 成功
failed: 失败
```

正则：

```plain
^[a-zA-Z_]+[:：]
```

---

### 规则3 表格枚举
```plain
value | mapping
1 | 低危
```

检测：

```plain
包含 |
```

---

### 规则4 列表枚举
```plain
普通资产
重要资产
核心资产
```

检测：

```plain
连续短文本
```

---

# 十二、LLM Extraction
模块：

```plain
enum_extractor.py
```

职责：

```plain
利用LLM抽取枚举字段
```

输入：

```plain
EnumCandidate
```

输出：

```python
EnumExtraction {
    field: str
    mapping: dict
    source_text: str
}
```

Prompt示例：

```plain
Extract enum mapping from text.

Return JSON:

{
 "field": "...",
 "mapping": {
  "key": "value"
 }
}
```

---

# 十三、Schema Validator
模块：

```plain
enum_validator.py
```

职责：

```plain
校验LLM输出结构
```

规则：

```plain
field 不为空
mapping >= 2
mapping键值合法
```

使用：

```plain
pydantic
```

数据结构：

```python
ValidatedEnum {
    field: str
    mapping: dict
    confidence: float
}
```

---

# 十四、JSON Output
模块：

```plain
json_writer.py
```

职责：

```plain
保存抽取结果
```

输出文件：

```plain
enum_results.json
```

示例：

```json
[
 {
  "field": "risk_level",
  "mapping": {
   "1": "低危",
   "2": "中危",
   "3": "高危"
  },
  "confidence": 0.94
 }
]
```

---

# 十五、Pipeline模块
模块：

```plain
extraction_pipeline.py
```

职责：

```plain
串联所有模块
```

示例流程：

```python
docs = load_document()

clean = clean_text(docs)

layout = analyze_layout(clean)

nodes = split_structure(layout)

candidates = detect_enum(nodes)

for c in candidates:

    enum = extract_enum(c)

    validated = validate_enum(enum)

    write_json(validated)
```

---

# 十六、Artifacts（调试数据）
系统必须保存中间数据：

```plain
artifacts/
```

保存内容：

```plain
parsed.json
cleaned.json
layout_blocks.json
nodes.json
enum_candidates.json
```

目的：

```plain
方便调试
```

---

# 十七、性能优化
### 1 枚举检测过滤
减少：

```plain
LLM调用
```

目标：

```plain
减少80%
```

---

### 2 并行处理
使用：

```plain
asyncio
```

---

### 3 Token控制
限制：

```plain
chunk < 500 tokens
```

---

# 十八、评估系统
使用：

```plain
Ragas
```

数据集：

```plain
enum_benchmark_dataset.json
```

指标：

| 指标 | 说明 |
| --- | --- |
| Precision | 抽取准确率 |
| Recall | 抽取覆盖率 |
| JSON Valid Rate | JSON合法率 |


---

# 十九、成功标准
系统达到：

```plain
枚举抽取准确率 ≥90%
```

并能稳定处理：

```plain
PDF
Word
技术文档
```

---

