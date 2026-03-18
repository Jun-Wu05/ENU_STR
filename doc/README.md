# 文档索引

这里是项目文档导航。按下面顺序读，最容易理解整个项目。

## 先读这些

- [AGENTS.md](AGENTS.md) - 角色分工和协作规则
- [prd.md](prd.md) - 项目目标和最终要做什么
- [architecture.md](architecture.md) - 模块分层和数据流
- [configuration.md](configuration.md) - `.env` 和 LLM 配置说明
- [runbook.md](runbook.md) - 日常运行和排障手册

## 按开发阶段读

- [agent-task.md](agent-task.md) - Stage 2 任务拆分
- [agent-task-stage3.md](agent-task-stage3.md) - Stage 3 枚举检测
- [agent-task-stage4.md](agent-task-stage4.md) - Stage 4 枚举抽取
- [agent-task-stage5-stage6-llamaindex.md](agent-task-stage5-stage6-llamaindex.md) - Stage 5/6 校验和输出
- [agent-task-workflow-llamaindex.md](agent-task-workflow-llamaindex.md) - LlamaIndex Workflow 编排

## 读法建议

1. 先看 `prd.md`，知道项目要解决什么问题。
2. 再看 `architecture.md`，知道各层怎么配合。
3. 然后按 Stage 顺序看任务文档。
4. 如果只是想快速跑项目，直接读根目录 `README.md`。
