# Stage 5 / Stage 6（LlamaIndex Workflow）任务拆分文档

这份文档把当前项目在 `LlamaIndex Reader + Workflow + OpenAILike` 之上的最后两层补齐：

- **Stage 5 = Schema Validator**
- **Stage 6 = JSON Output**

目标不是重写 Stage 4，而是把当前 `EnumExtraction` 收成稳定、可落盘的最终结果。

---

# 职责边界

## Stage 5
输入：
- `EnumExtraction`

输出：
- `ValidatedEnum`

职责：
- 字段存在性校验
- mapping 最低合法性校验
- 结构标准化
- 去重

不做：
- LLM prompt
- 响应解析
- 重试策略

## Stage 6
输入：
- `ValidatedEnum[]`

输出：
- JSON 文件

职责：
- 序列化
- 路径控制
- 最终文件落盘

不做：
- 字段修正
- mapping 修正
- 置信度重算

---

# 推荐文件路径

```plain
src/validation/__init__.py
src/validation/validation_models.py
src/validation/enum_validator.py

src/output/__init__.py
src/output/json_writer.py

tests/test_enum_validator.py
tests/test_json_writer.py
tests/test_stage5_stage6_workflow.py
```

---

# Task 列表

# Task 1 — 创建 `src/validation/` 包与 `ValidatedEnum`
目标：
- 建立 Stage 5 输出模型
- 使用 `pydantic`

# Task 2 — 创建 `EnumValidator` 类骨架
目标：
- 定义 `validate_extraction`
- 定义 `validate_collection`

# Task 3 — 实现 field 非空校验
目标：
- `field` 为空直接无效

# Task 4 — 实现 mapping 最低合法性校验
目标：
- key/value 非空
- 至少 2 项

# Task 5 — 实现最小 field 标准化
目标：
- 去空白
- 保持稳定输出

# Task 6 — 实现最小 mapping 标准化
目标：
- 字符串化
- 去空项

# Task 7 — 实现 confidence 合法性约束
目标：
- 约束在 `0~1`

# Task 8 — 完成 `validate_extraction`
目标：
- 单条 extraction 校验成功后产出 `ValidatedEnum`

# Task 9 — 完成 `validate_collection`
目标：
- 过滤无效结果
- 去重

# Task 10 — 创建 `src/output/` 包与 `JsonWriter`
目标：
- 建立 Stage 6 输出层

# Task 11 — 实现最终 JSON payload 结构
目标：
- 输出 `field / mapping / confidence`

# Task 12 — 实现写文件与路径控制
目标：
- 默认 `enum_results.json`
- 支持传入自定义路径

# Task 13 — 接入 `DocumentWorkflow`
目标：
- Stage 4 后串接 Stage 5
- Stage 5 后串接 Stage 6

# Task 14 — Stage 5/6 集成测试
目标：
- `EnumExtraction -> EnumValidator -> JsonWriter`
- workflow 全链路最终输出验证

---

# 第一批最适合推进的任务

建议先做 `Task 1-4`。

原因：
- 先把 Stage 5 模型和规则立住
- 不会过早侵入 workflow 主链路
- validator 稳定后，writer 和 workflow 接入返工最少

---

# 第一批最小验收标准

## Task 1
- 新增：
  - `src/validation/__init__.py`
  - `src/validation/validation_models.py`
- `ValidatedEnum` 至少包含：
  - `field`
  - `mapping`
  - `confidence`

## Task 2
- 新增：
  - `src/validation/enum_validator.py`
- 存在：
  - `EnumValidator`
  - `validate_extraction()`
  - `validate_collection()`

## Task 3
- `field` 为空时无效

## Task 4
- mapping 清洗后少于 2 项时无效

---

# 关键提醒

- 不要把 Stage 5 写成 Stage 4 的补丁层
- 不要把 Stage 6 写成 validator
- workflow 接入应发生在 validator / writer 自身稳定之后
