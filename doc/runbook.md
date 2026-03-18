# 运行手册

这份手册只保留日常最常用的运行和排障信息。

## 常用命令

1. 安装依赖

```powershell
pip install -r requirements.txt
```

2. 跑一个最小样例

```powershell
python main.py data\word_short.pdf
```

3. 跑长文档并保存中间产物

```powershell
python main.py data\word_long.pdf --save-artifacts --output-path artifacts\enum_results.json
```

4. 只看 Stage 1-3

```powershell
python main.py data\word_short.pdf --disable-extraction --save-artifacts
```

## `artifacts/` 说明

- `parsed.json`：原始解析结果。
- `cleaned.json`：清洗后的文本。
- `layout.json`：布局分析结果。
- `nodes.json`：结构切分后的节点。
- `enum_candidates.json`：Stage 3 候选。
- `enum_extractions.json`：Stage 4 抽取结果。
- `validated.json`：Stage 5 校验结果。
- `enum_results.json`：最终 Stage 6 输出。

## 常见排障

- 如果 `Validated Enums: 0`，先检查是否加了 `--disable-extraction`。
- 如果 LLM 不生效，先确认根目录 `.env` 或系统环境变量里的 `ENU_LLM_API_BASE`、`ENU_LLM_API_KEY`、`ENU_LLM_MODEL`。
- 如果 DOCX 解析失败，先确认依赖已安装，尤其是 `python-docx` 和 `docx2txt`。
- 如果结果里噪声太多，优先看 `artifacts/enum_candidates.json`，问题通常出在 Stage 3，而不是最终输出。
