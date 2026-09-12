"""题目 40：FastAPI WebSocket 会话流。

背景：Agent 前端需要通过 WebSocket 接收 token、tool、summary、error 事件。交付 `solution.py`、`test_solution.py`，
测试使用 Starlette/FastAPI TestClient 或 WebSocket 测试工具，不接真实模型。

【必须定义】
1. `@dataclass(frozen=True) class WsEvent`：`event: Literal["token", "tool", "summary", "error"]`、`data: dict[str, object]`。
2. `class SessionHub`：异步 `connect(session_id: str) -> asyncio.Queue[WsEvent]`、`disconnect(session_id, queue) -> None`、
   `publish(session_id, event: WsEvent) -> int`；返回当前接收者数量；同一 session 可有多个连接。
3. `create_app(hub: SessionHub, api_key: str) -> FastAPI`：
   - WebSocket `/ws/{session_id}`：首条 client message 必须是 `{"type":"auth","api_key":"..."}`；失败 close code=1008。
   - 鉴权成功后持续发送 hub 事件，客户端发送 `{"type":"ping"}` 时回复 `{"type":"pong"}`；断开时清理队列。
   - `POST /sessions/{session_id}/events`：校验 event/data 后 publish，返回接收者数量。
4. 发送循环必须处理客户端断开、取消和队列关闭；不能让一个慢连接阻塞其他连接。

【必须掌握】WebSocket 生命周期、asyncio.Queue、多个消费者、Pydantic/JSON 校验、close code、FastAPI 路由和异常清理。
不要把 api_key 放进广播事件；不要在 publish 中等待网络发送。

【验收】鉴权成功/失败；token/tool/summary 事件；ping/pong；多个连接；未知 session；非法事件；慢连接；客户端断开和 app shutdown。至少 12 个测试。

【建议目录】`models.py` 放 `WsEvent/EventName`；`hub.py` 放 `SessionHub`；`app.py` 放 FastAPI 路由和发送循环；
`solution.py` 统一导出。关键语法：`asyncio.create_task(sender(...))` 并行发送；`finally: await hub.disconnect(...)`
保证清理；`await websocket.close(code=1008)` 表示策略违规；`queue.put_nowait(event)` 避免发布者等待慢连接。
"""

__all__: list[str] = []

# 进阶验收：增加连接心跳超时、每连接队列上限、广播背压指标和 lifespan shutdown 清理。

# ============================================================================
# FastAPI WebSocket 入门（底层基于 Starlette）
# ============================================================================
# - ``@app.websocket("/ws/{session_id}")`` 注册 WebSocket 路由；先 ``await websocket.accept()``。
# - ``receive_json``/``send_json`` 收发 JSON；``close(code=1008)`` 表示策略/鉴权失败。
# - 客户端断开时通常抛 ``WebSocketDisconnect``，应在 ``finally`` 中清理队列。
# - ``asyncio.Queue`` 是标准库，不是 FastAPI；publish 应使用 ``put_nowait``，不要让慢连接阻塞广播。
# - HTTP 事件入口仍可用 Pydantic ``BaseModel`` 校验 event/data；api_key 只放在鉴权消息，
#   不要放进广播事件。同步测试使用 ``TestClient.websocket_connect``，无需真实服务器。
