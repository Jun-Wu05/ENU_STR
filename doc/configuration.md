# 配置说明

这个项目的配置主要围绕 `OpenAILike` 和工作流开关展开。

## 环境变量

- `ENU_LLM_API_BASE`：OpenAI-compatible 接口地址。
- `ENU_LLM_API_KEY`：接口密钥。
- `ENU_LLM_MODEL`：模型名称。

## 配置优先级

当前读取顺序是：

1. 命令行参数
2. 系统环境变量
3. 根目录 `.env`
4. 代码默认值

也就是说，你可以把常用的 LLM 配置写进根目录 `.env`，临时调试时再用 PowerShell 覆盖。

## `.env` 示例

```env
ENU_LLM_API_BASE=https://your-openai-compatible-endpoint/v1
ENU_LLM_API_KEY=your-api-key
ENU_LLM_MODEL=your-model-name
```

## 常用启动方式

- 跑完整流程：

```powershell
python main.py data\word_short.pdf --save-artifacts
```

- 只跑解析、清洗、布局、切分和检测：

```powershell
python main.py data\word_short.pdf --disable-extraction --save-artifacts
```

## 注意点

- 根目录 `.env` 会自动读取，但不会覆盖你已经在系统里设置好的环境变量。
- 如果没有配置 LLM，项目仍能跑到检测和验证前的流程，只是不会做真实抽取。
