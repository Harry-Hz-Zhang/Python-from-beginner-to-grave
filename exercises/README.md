# Python Agent 实战题库 (Exercises)

本目录包含面向 Python 工程开发与大模型 Agent 开发的 51 道分层实战练习题及对应独立参考答案。

## 目录与组织形式

- 每个 `exercise_*` 目录是一道独立题目，题面全部写在该目录的 `__init__.py` 顶部。
- 对应的 `exercise_*_answer` 是独立参考工程，用于对照公开 API、职责边界、异常处理和测试思路，不会覆盖你的实现。
- 题面统一包含：
  - `必须定义`：需要创建的 class、Enum、dataclass、Protocol 和函数的精确签名。
  - `必须掌握`：本题要练的 Python 语法、标准库或框架 API。
  - `验收`：必须覆盖的正常、边界、失败、超时或取消场景。

## 学习路线建议

如果你是 Python 工程初学者，建议按以下顺序学习：
1. **入门主线**：先完成 04-20（01-03 已从主线毕业，可直接复习），参考答案通常控制在约 70-90 行，要求在单一主线中补齐一个真实工程边界。
2. **轻量选修**：继续完成 21-35，参考答案约 70-110 行，引入主流 Agent 框架经典模板。
3. **工程选修**：完成 36-45，答案通常 90-130 行，练习事务、并发、可靠性与可观测性。
4. **综合收束**：完成 46-50（110-140 行左右综合练习）与 51 期末大作业（400-900 行可运行的 Agent 服务主链路）。

## 推荐练习流程

建议在对应题目目录中创建 `solution.py` 和 `test_solution.py`，不要修改题面。
先看题面的“必须定义”，照着签名写空实现，再运行测试驱动实现；遇到不理解的语法先查“必须掌握”列表。

```bash
# 单题测试与静态检查示例
uv run pytest exercises/exercise_01_oop_inventory/test_solution.py -q
uv run ruff check exercises/exercise_01_oop_inventory
```

推荐题目目录结构：
```text
exercises/exercise_01_oop_inventory/
├── __init__.py       # 只读题面
├── solution.py       # 你的实现
└── test_solution.py  # 你的测试
```

## 51 题目录一览

| 阶段 | 编号 | 题目 | 主要练习重点 |
| --- | --- | --- | --- |
| 入门主线 | 01 | 广告素材库存 | dataclass、Enum、dict、类方法 |
| 入门主线 | 02 | 调用计数装饰器 | 闭包、wrapper、functools.wraps |
| 入门主线 | 03 | 非空行生成器 | splitlines、for、yield |
| 入门主线 | 04 | 工作区文件边界 | pathlib、UTF-8、resolve 沙箱、原子 replace |
| 入门主线 | 05 | 线程池可靠批处理 | ThreadPoolExecutor、Future、按项重试、顺序 |
| 入门主线 | 06 | 事件分片聚合 | Counter、分片 merge、占比、稳定排序 |
| 入门主线 | 07 | 异步并发治理 | gather、Semaphore、timeout、取消清理 |
| 入门主线 | 08 | 异步 Queue worker pool | 有界队列、sentinel、背压、结果排序 |
| 入门主线 | 09 | 分层不可变配置 | os.environ、dataclass、profile、校验 |
| 入门主线 | 10 | 工具注册与隔离 | dict、ToolSpec、元数据、错误 envelope |
| 基础工程 | 11 | FastAPI JSON 契约 | Pydantic 批量模型、middleware、request-id |
| 基础工程 | 12 | HTTP 上游治理 | httpx、超时、5xx 重试、异常分类 |
| 基础工程 | 13 | 后台任务生命周期 | create_task、注册表、done callback、取消 |
| 基础工程 | 14 | sqlite3 事务消息库 | 批量原子写、LIKE 查询、参数绑定、删除 |
| 基础工程 | 15 | 不可变消息边界 | dataclass、严格 JSON、脱敏、历史合并 |
| 基础工程 | 16 | 会话分页与 TTL | dict、切片、注入时钟、过期清理、搜索 |
| 基础工程 | 17 | 上传摘要校验 | hashlib、分块上限、compare_digest、审计 |
| 基础工程 | 18 | 线程安全幂等 | set、Lock、结果缓存、失败统计 |
| 基础工程 | 19 | 结构化可观测性 | logging、ContextVar、脱敏、指标快照 |
| 基础工程 | 20 | JSON 健康 envelope | asdict、深复制、严格 schema、批量编解码 |
| 轻量选修 | 21 | LangChain Runnable 提示词 | PromptTemplate、RunnableLambda、批量 invoke |
| 轻量选修 | 22 | Pydantic 工具结果 | BaseModel、JSON schema、ValidationError、envelope |
| 轻量选修 | 23 | LangGraph 状态追踪 | StateGraph、单例编译、trace、状态校验 |
| 轻量选修 | 24 | 评分路由与复核 | if/elif、置信度、review 阈值、统计 |
| 轻量选修 | 25 | 计划重试与复盘 | PlanStep、重试、错误收集、revision |
| 轻量选修 | 26 | 结构化历史压缩 | 字符串切片、Message、预算、摘要标记 |
| 轻量选修 | 27 | Skill frontmatter 发现 | Path、Markdown、元数据、排序 |
| 轻量选修 | 28 | Skill 安全发布 | zipfile、成员校验、路径穿越、安全解压 |
| 轻量选修 | 29 | 子 Agent 深度脱敏 | Mapping、策略对象、深度/长度、循环检测 |
| 轻量选修 | 30 | Agent 服务层 | fake LLM、request-id、缓存、错误 envelope |
| 轻量选修 | 31 | 泛型仓库边界 | PEP 695、Protocol、upsert、快照、predicate |
| 轻量选修 | 32 | LRU + TTL 缓存 | functools、过期、淘汰、注入时钟 |
| 轻量选修 | 33 | 时间窗口限流 | dict 计数、窗口边界、retry_after、时钟 |
| 轻量选修 | 34 | SSE 事件流 | 异步生成器、heartbeat、id、多行 data |
| 轻量选修 | 35 | 可取消 CLI worker | argparse、signal、timeout、退出码、JSON |
| 工程选修 | 36 | JSONL 版本迁移 | dataclass、JSON、惰性迭代、原子 replace |
| 工程选修 | 37 | JWT/RBAC 安全 | PyJWT、claims、Bearer、最小权限 |
| 工程选修 | 38 | 事件溯源审计 | EventStore、聚合重放、乐观锁、脱敏 |
| 工程选修 | 39 | pytest 工程 | fake、fixture、AsyncMock、monkeypatch、契约测试 |
| 工程选修 | 40 | WebSocket 会话流 | FastAPI、Queue、多连接、ping/pong、断开清理 |
| 工程选修 | 41 | SQLite 最小迁移器 | sqlite3、事务、版本表、回滚 |
| 工程选修 | 42 | 内存 Outbox | 幂等键、状态转换、一次重试 |
| 工程选修 | 43 | 内存租约 | TTL、fencing token、Lock |
| 工程选修 | 44 | 12-factor 配置 | 环境变量、profile、secret 脱敏 |
| 工程选修 | 45 | 异步性能基准 | perf_counter、warmup、p95、回归检测 |
| 综合收束 | 46 | 混合检索 RAG | 倒排检索、向量相似度、融合排序 |
| 综合收束 | 47 | MCP 工具服务 | JSON-RPC、tool schema、错误隔离 |
| 综合收束 | 48 | LLM 评估基准 | fake LLM、评分器、数据集、回归门禁 |
| 综合收束 | 49 | Prompt 安全防护 | 注入检测、敏感信息过滤、策略决策 |
| 综合收束 | 50 | 模型路由与降级 | 能力排序、fallback、usage 成本 |
| 综合收束 | 51 | Agent 应用期末综合题 | LangChain、LangGraph、AgentScope、FastAPI、SSE、记忆、幂等、超时与取消 |

## 参考答案导包与独立运行

每个 `exercise_*_answer` 目录都可以单独运行。例如：

```bash
uv run python exercises/exercise_36_jsonl_schema_migration_answer/solution.py
uv run python -m exercise_37_jwt_rbac_security_answer.solution
```

拆包答案支持直接从包级入口导入（由 `pythonpath` 包含 `exercises` 保证）：

```python
from exercise_39_pytest_fakes_contracts_answer import AgentService, FakeDirClient
```
