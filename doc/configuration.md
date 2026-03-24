# 配置说明

这个项目的配置主要围绕 `OpenAILike` 和工作流开关展开。

## 环境变量

- `ENU_LLM_API_KEY`：共享接口密钥。
- `ENU_LLM_API_KEY_NVIDIA`：NVIDIA provider 的密钥。
- `ENU_LLM_API_KEY_XXX`：其他备用 provider 的密钥，按你在 Python 里定义的 provider 名称来加。

## 配置优先级

当前读取顺序是：

1. 命令行参数
2. 系统环境变量
3. 根目录 `.env`
4. 代码默认值

也就是说，`.env` 里只放 API key。`base_url`、`model`、`priority` 和 fallback 顺序都在 Python 里定义。

## `.env` 示例

```env
ENU_LLM_API_KEY=your-api-key
ENU_LLM_API_KEY_NVIDIA=your-nvidia-api-key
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
