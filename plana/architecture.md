# 1. 系统概述
Enum Extraction System 用于从技术文档（PDF / Word）中自动识别并抽取 **枚举字段（Enum Fields）**，并输出标准 JSON 结构。

典型应用场景：

```latex
日志字段枚举
安全设备日志规范
API接口文档
数据标准规范
```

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

# 2. 系统总体架构
系统采用 **Pipeline + LLM Extraction 架构**。

整体流程：

```latex
Document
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

设计原则：

```latex
解析层、清洗层、理解层、输出层解耦
```

---

# 3. 系统模块架构
系统模块分为 **六层**：

```latex
Input Layer
Parsing Layer
Cleaning Layer
Structure Layer
Extraction Layer
Output Layer
```

模块关系：

```latex
Input
↓
Parser
↓
Cleaner
↓
Layout Analyzer
↓
Structure Splitter
↓
Enum Detector
↓
LLM Extractor
↓
Validator
↓
Output
```

---

# 4. 系统模块说明
## 4.1 Input Layer
输入来源：

```latex
PDF
Word
```

输入结构：

```python
RawDocument {
    file_path: str
    file_type: str
}
```

---

# 4.2 Parsing Layer
模块：

```plain
loader.py
```

职责：

```plain
解析文档
```

技术：

```plain
PyMuPDF
LlamaIndex Reader
```

输出：

```python
ParsedDocument {
    pages: List[Page]
}
```

Page：

```python
Page {
    page_number: int
    text: str
}
```

---

# 4.3 Cleaning Layer
模块：

```plain
cleaner.py
```

职责：

```plain
修复解析后的文本问题
```

清洗规则：

| 问题 | 示例 |
| --- | --- |
| 跨行枚举 | 1：\n低危 |
| 多余空行 | 段落间空行 |
| OCR字符错误 | l → 1 |


输出：

```python
CleanDocument {
    text: str
}
```

---

# 4.4 Layout Layer
模块：

```plain
layout_analyzer.py
```

职责：

```plain
识别文档结构
```

结构类型：

```plain
title
paragraph
list
table
```

输出：

```python
LayoutBlock {
    type: str
    text: str
    page: int
}
```

示例：

```json
{
 "type": "list",
 "text": "1：低危"
}
```

---

# 4.5 Structure Layer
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
 "text": "风险等级：1：低危 2：中危 3：高危"
}
```

---

# 4.6 Detection Layer
模块：

```plain
enum_detector.py
```

职责：

```plain
识别枚举候选文本
```

检测规则：

| 规则 | 示例 |
| --- | --- |
| 数字枚举 | 1: high |
| KeyValue枚举 | success: ok |
| 表格枚举 | 1 |
| 列表枚举 | 普通资产 |


输出：

```python
EnumCandidate {
    node_id: str
    text: str
}
```

---

# 4.7 Extraction Layer
模块：

```plain
enum_extractor.py
```

职责：

```plain
调用LLM抽取枚举字段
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
}
```

---

# 4.8 Validation Layer
模块：

```plain
enum_validator.py
```

职责：

```plain
校验抽取结果
```

规则：

```plain
field 不为空
mapping ≥2
```

技术：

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

# 4.9 Output Layer
模块：

```plain
json_writer.py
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
  }
 }
]
```

---

# 5. 数据流架构
系统数据流：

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

# 6. Pipeline控制模块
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

clean_doc = clean_text(docs)

layout = analyze_layout(clean_doc)

nodes = split_structure(layout)

candidates = detect_enum(nodes)

for c in candidates:

    enum = extract_enum(c)

    validated = validate_enum(enum)

    save_json(validated)
```

---

# 7. 中间数据存储
系统保存调试数据：

```plain
artifacts/
```

文件：

```plain
parsed.json
cleaned.json
layout_blocks.json
nodes.json
enum_candidates.json
```

目的：

```plain
便于调试
```

---

# 8. 性能设计
优化策略：

### Detector过滤
减少：

```plain
LLM调用
```

目标：

```plain
减少80%
```

---

### 并行处理
技术：

```plain
asyncio
```

---

### Token控制
限制：

```plain
chunk < 500 tokens
```

---

# 9. 评估系统
评估工具：

```plain
Ragas
```

评估指标：

| 指标 | 说明 |
| --- | --- |
| Precision | 抽取准确率 |
| Recall | 覆盖率 |
| JSON Valid Rate | JSON合法率 |


---

# 10. 系统目录结构
推荐结构：

```latex
enum-extraction/

data/
docs/

src/

ingestion/
loader.py
cleaner.py
layout_analyzer.py
structure_splitter.py

detection/
enum_detector.py

extraction/
enum_extractor.py
enum_validator.py

pipeline/
extraction_pipeline.py

output/
json_writer.py

evaluation/
run_eval.py

main.py
```

---

# 11. 系统扩展
未来扩展方向：

```plain
Agent校验
多语言文档
结构图解析
```



