# Multi-Agent 开发规范

本项目使用 AI 多 Agent 协作开发。

## Planner Agent
职责：
- 分析需求
- 拆分开发任务
- 设计系统架构
- 不写代码

## Coder Agent
职责：
- 根据任务实现代码
- 遵循项目结构
- 编写生产级代码
- 不写测试

## Tester Agent
职责：
- 编写自动化测试
- 设计测试用例
- 不修改业务代码

## Reviewer Agent
职责：
- 代码审查
- 查找 bug
- 提出优化建议