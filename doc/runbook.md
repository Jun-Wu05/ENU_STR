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

5. 测试短 PDF

```powershell
python main.py data\word_short.pdf --save-artifacts
```

6. 测试长 PDF

```powershell
python main.py data\word_long.pdf --save-artifacts --output-path artifacts\enum_results.json
```

7. 测试简单 DOCX

```powershell
python main.py data\simple_enum_sample.docx --save-artifacts --output-path artifacts\enum_results.json
```

8. 测试附录枚举 DOCX

```powershell
python main.py "data\附录枚举值测试.docx" --save-artifacts --output-path artifacts\appendix_results.json
```

9. 关闭进度输出

```powershell
python main.py data\word_short.pdf --save-artifacts --no-progress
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
- 如果 LLM 不生效，先确认根目录 `.env` 或系统环境变量里的 `ENU_LLM_API_KEY`、`ENU_LLM_API_KEY_NVIDIA` 等 provider key。
- 如果 DOCX 解析失败，先确认依赖已安装，尤其是 `python-docx` 和 `docx2txt`。
- 如果输入文件是 `.doc`，当前版本不支持；请先转换成 `.docx` 或 PDF。
- 如果结果里噪声太多，优先看 `artifacts/enum_candidates.json`，问题通常出在 Stage 3，而不是最终输出。
