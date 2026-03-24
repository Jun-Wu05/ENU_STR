# ENU_STR

一个用来从技术文档里识别、抽取枚举字段的 Python 项目。

它的主链路是：
`Reader -> Cleaner -> Layout Analyzer -> Structure Splitter -> Enum Detector -> Enum Extractor -> Validator -> JSON Output`

如果你刚接手这个项目，先看这三样：
1. [doc/README.md](doc/README.md) - 文档导航
2. [doc/configuration.md](doc/configuration.md) - 配置和 `.env` 说明
3. [doc/runbook.md](doc/runbook.md) - 运行和排障手册
4. [main.py](main.py) - 项目入口
5. `tests/` - 现有回归测试

## 快速开始

1. 激活环境：
```powershell
conda activate Enumerated_env
```

2. 安装依赖：
```powershell
pip install -r requirements.txt
```

3. 配置 LLM（OpenAI-compatible，例如捷荣模型）：
```powershell
$env:ENU_LLM_API_KEY="your-api-key"
$env:ENU_LLM_API_KEY_NVIDIA="your-nvidia-api-key"
```

不同 provider 的 `base_url`、`model` 和 `priority` 都写在 Python 里，`.env` 里只放 key。  
如果你要加备用 provider，通常只需要再补一个类似 `ENU_LLM_API_KEY_XXX` 的 key。

4. 跑一个样例：
```powershell
python main.py data\word_short.pdf --save-artifacts
```

## 目录说明

- `src/ingestion/`：解析、清洗、布局分析、切分
- `src/detection/`：枚举候选检测
- `src/extraction/`：LLM 抽取
- `src/validation/`：结果校验
- `src/output/`：JSON 输出
- `data/`：测试样本
- `artifacts/`：运行产物
- `tests/`：pytest 回归

## 测试

运行全部测试：
```powershell
python -m pytest -q
```

只跑 Stage 1-3 冒烟：
```powershell
python main.py data\word_short.pdf --disable-extraction --save-artifacts
```

测试常用样例：
```powershell
python main.py data\word_short.pdf --save-artifacts
python main.py data\word_long.pdf --save-artifacts --output-path artifacts\enum_results.json
python main.py data\simple_enum_sample.docx --save-artifacts --output-path artifacts\enum_results.json
python main.py "data\附录枚举值测试.docx" --save-artifacts --output-path artifacts\appendix_results.json
```

## 文档

项目文档现在统一放在 `doc/` 下。
建议先读 `doc/README.md`，再按任务顺序看 Stage 2 到 Stage 6 的文档。
