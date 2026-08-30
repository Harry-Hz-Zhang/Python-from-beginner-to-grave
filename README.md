# Python Agent Engineering Exercises

这是一个由简到难的 Python 工程与大模型 Agent 练习集。题目从当前
`vip-agent-py` / Java `ads-agent` 项目中抽离真实场景，但每题都被缩小成可以独立
完成的小任务。你不需要一次实现完整 Agent；只要按题面定义的 class、函数签名和验收
规则完成当前题目即可。

## 使用方式

```bash
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
uv sync
uv run pytest
uv run ruff check .
```

每个 `exercise_*` 目录是一道独立题目，题面全部写在该目录的 `__init__.py` 顶部；对应的
`exercise_*_answer` 是独立参考工程，不会覆盖你的实现。题面统一包含：

- `必须定义`：需要创建的 class、Enum、dataclass、Protocol 和函数的精确签名。
- `必须掌握`：本题要练的 Python 语法、标准库或框架 API。
- `验收`：必须覆盖的正常、边界、失败、超时或取消场景。

如果你是 Python 工程初学者，先按顺序完成 04-20（01-03 已从主线毕业，可直接复习）；完成后可继续 21-35。04-35 的参考答案通常控制在约 70-90 行，要求在单一主线中补齐一个真实工程边界；36-45 是可拆包的工程题，答案通常 90-130 行；46-50 是 110-140 行左右的综合练习；51 是 400-900 行的期末综合工程题。

建议在对应目录创建 `solution.py` 和 `test_solution.py`，不要修改题面。先看题面的
“必须定义”，照着签名写空实现，再运行测试驱动实现；不理解某个语法时，先查该题的
“必须掌握”列表。单题运行示例：

```bash
uv run pytest exercise_01_oop_inventory/test_solution.py -q
uv run ruff check exercise_01_oop_inventory
```

参考答案也按“每题一个小工程”组织：简单题保留一个 `solution.py`，复杂题才拆成多个
模块，并由入口文件统一导出。这样可以练习导包，同时避免为了形式增加空壳层：

```text
exercise_36_jsonl_schema_migration_answer/
├── __init__.py       # 包级导出
├── models.py         # dataclass 与异常
├── codec.py          # JSON 编解码、版本迁移
├── storage.py        # 惰性读取、原子写入
└── solution.py       # 统一入口与 demo 自检
```

拆包题的每个模块都带中文 docstring 和关键行注释，先从 `solution.py` 看公开 API，再
进入具体模块。参考答案不会自动替换题目目录中的实现。

## 题目分层

| 阶段 | 编号 | 重点 |
| --- | --- | --- |
| 入门主线 | 01-03（复习）/04-10 | Python 对象、装饰器、生成器、Path 沙箱与原子写、线程池重试、Counter 聚合、gather 限并发、Queue worker、分层配置、工具注册 |
| 基础工程 | 11-20 | FastAPI 契约与 request-id、httpx 超时重试、后台任务表、sqlite3 事务、不可变消息序列化、会话分页与过期、分块摘要与大小限制、线程安全幂等、结构化日志、JSON envelope |
| 轻量选修 | 21-35 | LangChain Prompt/Runnable、Pydantic 工具结果、LangGraph 状态与分支、路由评分、计划重试/复盘、历史压缩、Skill frontmatter/发布校验、递归脱敏、fake Agent、泛型仓库、缓存失效、时间窗口限流、SSE 心跳、可取消 CLI |
| 工程选修 | 36-45 | JSONL、JWT、事件、pytest、WebSocket、SQLite、Outbox、租约、配置、基准 |
| 综合收束 | 46-51 | RAG、MCP、LLM 评估、Prompt 安全、模型路由，以及 LangChain/LangGraph/AgentScope/FastAPI 综合应用 |

## 51 题目录

| 编号 | 题目 | 主要练习 |
| --- | --- | --- |
| 01 | 广告素材库存 | dataclass、Enum、dict、类方法 |
| 02 | 调用计数装饰器 | 闭包、wrapper、functools.wraps |
| 03 | 非空行生成器 | splitlines、for、yield |
| 04 | 工作区文件边界 | pathlib、UTF-8、resolve 沙箱、原子 replace |
| 05 | 线程池可靠批处理 | ThreadPoolExecutor、Future、按项重试、顺序 |
| 06 | 事件分片聚合 | Counter、分片 merge、占比、稳定排序 |
| 07 | 异步并发治理 | gather、Semaphore、timeout、取消清理 |
| 08 | 异步 Queue worker pool | 有界队列、sentinel、背压、结果排序 |
| 09 | 分层不可变配置 | os.environ、dataclass、profile、校验 |
| 10 | 工具注册与隔离 | dict、ToolSpec、元数据、错误 envelope |
| 11 | FastAPI JSON 契约 | Pydantic 批量模型、middleware、request-id |
| 12 | HTTP 上游治理 | httpx、超时、5xx 重试、异常分类 |
| 13 | 后台任务生命周期 | create_task、注册表、done callback、取消 |
| 14 | sqlite3 事务消息库 | 批量原子写、LIKE 查询、参数绑定、删除 |
| 15 | 不可变消息边界 | dataclass、严格 JSON、脱敏、历史合并 |
| 16 | 会话分页与 TTL | dict、切片、注入时钟、过期清理、搜索 |
| 17 | 上传摘要校验 | hashlib、分块上限、compare_digest、审计 |
| 18 | 线程安全幂等 | set、Lock、结果缓存、失败统计 |
| 19 | 结构化可观测性 | logging、ContextVar、脱敏、指标快照 |
| 20 | JSON 健康 envelope | asdict、深复制、严格 schema、批量编解码 |
| 21 | LangChain Runnable 提示词 | PromptTemplate、RunnableLambda、批量 invoke |
| 22 | Pydantic 工具结果 | BaseModel、JSON schema、ValidationError、envelope |
| 23 | LangGraph 状态追踪 | StateGraph、单例编译、trace、状态校验 |
| 24 | 评分路由与复核 | if/elif、置信度、review 阈值、统计 |
| 25 | 计划重试与复盘 | PlanStep、重试、错误收集、revision |
| 26 | 结构化历史压缩 | 字符串切片、Message、预算、摘要标记 |
| 27 | Skill frontmatter 发现 | Path、Markdown、元数据、排序 |
| 28 | Skill 安全发布 | zipfile、成员校验、路径穿越、安全解压 |
| 29 | 子 Agent 深度脱敏 | Mapping、策略对象、深度/长度、循环检测 |
| 30 | Agent 服务层 | fake LLM、request-id、缓存、错误 envelope |
| 31 | 泛型仓库边界 | PEP 695、Protocol、upsert、快照、predicate |
| 32 | LRU + TTL 缓存 | functools、过期、淘汰、注入时钟 |
| 33 | 时间窗口限流 | dict 计数、窗口边界、retry_after、时钟 |
| 34 | SSE 事件流 | 异步生成器、heartbeat、id、多行 data |
| 35 | 可取消 CLI worker | argparse、signal、timeout、退出码、JSON |
| 36 | JSONL 版本迁移 | dataclass、JSON、惰性迭代、原子 replace |
| 37 | JWT/RBAC 安全 | PyJWT、claims、Bearer、最小权限 |
| 38 | 事件溯源审计 | EventStore、聚合重放、乐观锁、脱敏 |
| 39 | pytest 工程 | fake、fixture、AsyncMock、monkeypatch、契约测试 |
| 40 | WebSocket 会话流 | FastAPI、Queue、多连接、ping/pong、断开清理 |
| 41 | SQLite 最小迁移器 | sqlite3、事务、版本表、回滚 |
| 42 | 内存 Outbox | 幂等键、状态转换、一次重试 |
| 43 | 内存租约 | TTL、fencing token、Lock |
| 44 | 12-factor 配置 | 环境变量、profile、secret 脱敏 |
| 45 | 异步性能基准 | perf_counter、warmup、p95、回归检测 |
| 46 | 混合检索 RAG | 倒排检索、向量相似度、融合排序 |
| 47 | MCP 工具服务 | JSON-RPC、tool schema、错误隔离 |
| 48 | LLM 评估基准 | fake LLM、评分器、数据集、回归门禁 |
| 49 | Prompt 安全防护 | 注入检测、敏感信息过滤、策略决策 |
| 50 | 模型路由与降级 | 能力排序、fallback、usage 成本 |
| 51 | Agent 应用期末综合题 | LangChain、LangGraph、AgentScope、FastAPI、SSE、记忆、幂等、超时与取消 |

## 复杂度控制原则

- 04-20 每题一个主知识点 + 一个工程边界，参考答案约 70-90 行（01-03 不再扩题）。项目统一使用 Python 3.12+ 的内置泛型语法。
- 21-35 每题引入一个最经典的框架模板或可替换依赖，参考答案约 70-110 行；允许拆成少量模块，但不要为了形式拆包。
- 36-45 练习事务、并发、可靠性和可观测性，答案约 90-130 行；综合题必须留下可运行的 fake 或 demo 自检。
- 46-50 集中承载综合能力，答案约 110-140 行；所有外部模型、网络和向量服务都必须通过 fake/Protocol 注入。
- 第 51 题是期末综合题，答案拆成少量职责清晰的模块，总业务代码控制在 400-900 行（不含测试），覆盖一个可运行的 Agent 服务主链路。
- 一个知识点若已在前题练过，后题只把它当工具，不再附加重复的复杂验收。

## 参考答案实现边界

- 参考答案实现题面的核心路径和一个经典扩展，扩展必须有对应验收场景；禁止无业务价值的样板代码。
- 21-45 的答案可以拆成 models/service/adapters 等少量模块，入口文件统一导出；如果看不懂，应先完成 04-20 的同类标准库基础题。
- 46-51 组合多个知识点，保持 fake/Protocol 可替换和最小可验证主链路，不复制一套生产级框架。

## 统一验收约定

- 所有外部依赖都必须可替换为 fake；单元测试不得依赖真实密钥、网络、Redis 或数据库服务。
- 公开函数和类必须有中文 docstring；异常要转换为可理解的业务错误，不能静默吞掉。
- 对 01-20，只要求题面明确写出的正常与错误路径；选修题和综合题再额外练习取消、超时、资源释放等生产边界。
- 每题至少提供题面要求数量的测试；如果题面写“至少 8 个测试”，就不要只写 3 个。
- Agent 题目优先使用确定性 fake LLM，断言状态转移、工具参数和最终结构化结果，而不是断言模型自由文本。

## 参考答案导包方式

每个 `exercise_*_answer` 目录都可以单独运行。例如：

```bash
uv run python exercise_36_jsonl_schema_migration_answer/solution.py
uv run python -m exercise_37_jwt_rbac_security_answer.solution
```

拆包答案同时支持从包级入口导入：

```python
from exercise_39_pytest_fakes_contracts_answer import AgentService, FakeDirClient
```

在题目目录练习时，仍建议自己创建 `solution.py` 和 `test_solution.py`；答案目录只用于
对照类型、职责边界、异常处理和测试思路。

## 推荐提交格式

```text
exercise_01_oop_inventory/
├── __init__.py       # 只读题面
├── solution.py       # 你的实现
└── test_solution.py  # 你的测试
```

完成一题后，记录：设计取舍、复杂度、异常策略、测试命令和仍未覆盖的风险。
