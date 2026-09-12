# 当前项目说明

## 项目目的

本项目是一个面向 Python 工程开发与大模型 Agent 开发的分层习题集，约 50 道题。
题目来源于 `/Users/zhanghongze/Documents/ChatGPT/vip-agent-py` 项目（以及其中对应的 Java `ads-agent` 真实工程场景）：将原项目中的知识点、设计模式和工程问题抽离、缩小，整理成可以独立完成和验证的练习。

这里的目标不是复刻完整业务系统，而是通过逐题实现，掌握构建 Agent 服务所需的 Python 语法、标准库、框架 API、并发模型、可靠性、安全性和测试方法。

## 仓库结构

- `exercises/`：习题目录，包含 `exercise_01_...` 至 `exercise_51_...`（题面目录，`__init__.py` 顶部含契约）及对应 `exercise_*_answer`（独立参考工程）。
- `notes/`：用户个人学习笔记与核心知识点梳理专区。
- `docs/`：项目技术文档、架构设计与外部参考资料。
- `tests/`：题库完整性与 Smoke 回归测试。
- `README.md`：完整使用说明、51 题目录、阶段划分和统一验收约定。
- `pyproject.toml`：Python 3.12 项目配置及 FastAPI、LangChain、LangGraph、数据库、Redis、gRPC、MCP 等依赖。

## 题目范围

题目按难度递进：

1. 01-10：Python 入门主线，分别练 dataclass、字典、装饰器、生成器、Path、线程池、Counter、gather、Queue 和函数注册。
2. 11-20：基础工程主线，使用最小 FastAPI、httpx、后台 task、sqlite3、dataclass、内存存储、hashlib、幂等、logging 和 JSON。
3. 21-35：轻量选修，覆盖 LangChain、Pydantic、LangGraph、计划、上下文、Skill、缓存、限流、SSE 和 CLI 基础。
4. 36-45：工程选修，覆盖 JSONL、JWT、事件、pytest、WebSocket、SQLite、Outbox、租约、配置和基准。
5. 46-50：综合收束，覆盖 RAG、MCP、LLM 评估、Prompt 安全和模型路由，建议完成前 20 题后再做。

## AI 阅读与修改约定

- 先阅读本文件和 `README.md`，再阅读目标题目的 `__init__.py` 题面；需要参考实现时阅读同编号的 `_answer` 目录。
- 题目目录中的 `__init__.py` 是只读题面，通常只在对应目录新增或修改 `solution.py`、`test_solution.py`。
- 保持题目要求的类名、函数签名、状态值和错误行为；不要把单题扩展成完整生产框架。
- 01-20 是 Python 工程入门主线：每题保留一个主考点和少量自然扩展，参考答案通常约 30-90 行、尽量接近 70 行（第 01 题除外）；21-35 是轻量框架选修，LangChain/LangGraph 综合题可以超过 100 行；36-45 可按需选修。
- 优先使用确定性 fake、标准库和可替换依赖；测试不得依赖真实密钥、网络、Redis 或数据库服务。
- 异步题要处理取消、超时和资源释放；并发题要能验证并发上限；公开 API 应保持清晰并配有中文 docstring。

## 常用验证命令

```bash
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
uv sync
uv run pytest
uv run ruff check .
```

单题验证时，按 README 中的示例只运行对应题目的测试和 Ruff 检查。
