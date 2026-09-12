"""期末综合题：构建一个可测试的广告诊断 Agent 应用。

本题是整个题库的综合收束。请在本目录新增 ``solution.py``、若干业务模块和
``test_solution.py``；允许按 ``models/graph/service/app`` 拆包，但不要修改本题面。
所有模型调用、上游查询和时钟都必须可注入，测试不能依赖真实 API key、网络、Redis 或数据库。

## 背景

你要实现一个缩小版 VIP Ads Agent：用户提交广告主诊断请求，服务先恢复会话上下文，
判断任务难度；简单问题直接由 AgentScope Agent 回答，普通问题经过 Planner → Executor →
Revisor 循环，最后生成 Summary。HTTP 层提供同步 JSON 和 SSE 流式接口，支持 request-id、
API key、幂等缓存、超时和优雅关闭。业务层不应把 FastAPI、AgentScope 或 LangGraph 的细节
泄漏到所有模块中。

## 必须定义

建议目录（可以合并相邻小模块，但公开 API 名称必须保持）：

```text
exercise_51_agent_application_final_answer/
├── models.py              # Pydantic 请求模型、dataclass 领域结果、TypedDict 状态
├── memory.py              # SessionMemory：会话历史、分页、关闭
├── tools.py               # AgentScope Toolkit 与两个确定性广告工具
├── agentscope_runtime.py  # Msg 适配、AgentScope Agent 工厂、可注入 runner
├── planning.py            # LangChain ChatPromptTemplate/Runnable Planner
├── graph.py               # LangGraph StateGraph、节点、条件边、MemorySaver
├── service.py             # 超时、幂等、统一结果、SSE 事件流
├── app.py                 # FastAPI lifespan、鉴权、JSON/SSE 路由
├── solution.py            # 包级重导出与 demo 自检
└── test_solution.py       # 至少 18 个测试
```

1. ``AgentRequest(BaseModel)``：字段 ``request_id: str | None``、``session_id: str | None``、
   ``user_id: str``、``advertiser_id: str``、``user_input: str``、``preferred_difficulty: str | None``、
   ``max_revisions: int = 1``。去掉首尾空白；user_id/advertiser_id/user_input 不能为空；
   max_revisions 范围 0–2；difficulty 只能是 ``easy/normal``。
2. 冻结 ``PlanTask(task_id, instruction)``、``TaskResult(task_id, success, output, error=None)``、
   ``AgentResult(request_id, session_id, success, summary, difficulty, events, error=None)``；
   ``AgentEvent(seq, event, data)`` 的 event 只能是 ``context/tool/token/plan/revision/summary/error``。
3. ``SessionMemory``：异步 ``load(session_id, limit=6)``、``append(session_id, role, content)``、
   ``clear(session_id=None)``、``close()``。返回副本；空白输入和关闭后调用必须报错。
4. ``build_toolkit(account_data) -> Toolkit``：注册 AgentScope 工具 ``query_account`` 和
   ``recommend_action``，返回 ``ToolResponse``；工具不能修改传入数据，错误只能返回安全文本。
   ``AgentScopeRunner`` 必须把字符串包装为 ``Msg(name="user", role="user")``，调用注入的
   ``agent_factory(session_id, toolkit)``，再用 ``get_text_content()`` 提取回复。
5. ``Planner``：使用 ``ChatPromptTemplate`` + ``RunnableLambda``（或等价 Runnable 链），
   ``async plan(request, context) -> list[PlanTask]``。普通问题至少生成 2 个任务；输入含“指标/账户”
   时必须包含 ``query_account`` 任务；任务 id 稳定且不能重复。
6. ``AgentGraph``：用 ``StateGraph`` 实现以下主链路，并缓存编译结果：

   ```text
   START → context → understanding
                    ├─ easy → direct_agent → summary → END
                    └─ normal → planner → executor → revisor
                                                   ├─ executor（继续/重试）
                                                   └─ summary（完成或达到 revision 上限）→ END
   ```

   State 至少包含 request、history/context、difficulty、plan、cursor、task_results、
   revision_count、events、summary、error。``task_results`` 和 ``events`` 使用 reducer 追加，
   节点不得原地修改输入 state。每轮执行最多一次当前 task；失败时 Revisor 只能追加一次 retry task。
   图运行使用 ``MemorySaver`` 和 ``thread_id=request_id``，``recursion_limit`` 必须有限制。
7. ``AgentService.run(request) -> AgentResult``：完成校验、图执行、超时（``asyncio.wait_for``）、
   request_id 幂等（相同 request_id 返回完全相同结果）、会话历史追加和异常 envelope。
   ``stream(request) -> AsyncIterator[AgentEvent]``：使用 ``graph.astream(..., stream_mode="values")``
   按顺序产出事件；取消时回收任务并原样传播 ``CancelledError``；``close()`` 取消活动任务并关闭 memory。
8. ``create_app(service, api_key) -> FastAPI``：使用 ``lifespan`` 调用 service.close；实现：
   - ``GET /health/live`` → ``{"status":"ok"}``；
   - ``GET /health/ready`` → service 未关闭为 200，否则 503；
   - ``POST /v1/agent/runs``：只接受 ``x-api-key`` 或 ``Authorization: Bearer``，返回 JSON 结果；
   - ``POST /v1/agent/runs/stream``：返回 ``text/event-stream``，每条事件格式为
     ``event: <event>\\ndata: <JSON>\\n\\n``；
   - 中间件透传或生成 ``X-Request-ID``，鉴权失败 401，业务错误不泄露 traceback。

## 必须掌握

``Pydantic v2`` 模型校验、``dataclass(frozen=True)``、``TypedDict`` + ``Annotated[..., operator.add]``、
LangChain ``ChatPromptTemplate``/``RunnableLambda``、LangGraph ``StateGraph``/``START``/``END``/
``MemorySaver``/``astream``/条件边、AgentScope ``Msg``/``Toolkit``/``ToolResponse``/``ReActAgent``/
``InMemoryMemory``、FastAPI dependency/middleware/lifespan、异步任务取消、SSE 编码、幂等缓存、
Protocol 依赖注入和统一错误 envelope。

## 验收要求

至少 18 个测试，必须覆盖：

- 请求模型的空白、难度、revision 边界；
- AgentScope 工具 schema、Msg 包装、工具异常隔离；
- LangChain Planner 的任务数量、稳定 id、指标任务；
- LangGraph easy/normal 两条分支、executor 顺序、revisor 重试和上限、事件顺序、checkpointer thread；
- 会话历史恢复、分页副本和 close；
- service 超时、取消、幂等缓存、LLM 异常 envelope；
- FastAPI API key/Bearer、request-id、live/ready、JSON 成功/失败、SSE 格式与客户端断开。

不得断言真实模型自由文本；请使用 DeterministicAgent/FakeClock/FakePlanner 等 fake。完整参考答案
（不含测试）控制在 400–900 行，优先保持模块职责清晰；综合题不要求接入真实 OpenAI、DashScope、Redis、
向量库或 gRPC。``solution.py`` 运行时应有一个不需要密钥的 demo 自检。
"""

__all__: list[str] = []
