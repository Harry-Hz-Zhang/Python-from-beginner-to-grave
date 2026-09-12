"""题目 40 的 FastAPI WebSocket 与 HTTP 发布路由。"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict, Field

try:
    from .hub import SessionHub
    from .models import EventName, WsEvent
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from hub import SessionHub
    from models import EventName, WsEvent


class PublishRequest(BaseModel):
    """HTTP 发布事件的输入模型，禁止额外字段混入协议。"""

    model_config = ConfigDict(extra="forbid")
    event: EventName
    data: dict[str, object] = Field(default_factory=dict)


async def _sender(websocket: WebSocket, queue: asyncio.Queue[WsEvent]) -> None:
    """独立发送循环；取消或哨兵到达时结束，不阻塞接收循环。"""

    internal_queue = cast(asyncio.Queue[WsEvent | None], queue)
    while True:
        event = await internal_queue.get()
        if event is None:
            return
        await websocket.send_json({"event": event.event, "data": event.data})


def create_app(hub: SessionHub, api_key: str) -> FastAPI:
    """创建带 WebSocket 鉴权和 HTTP 广播入口的 FastAPI 应用。"""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """应用退出时唤醒并清空所有发送循环。"""

        del app
        try:
            yield
        finally:
            await hub.close()

    app = FastAPI(lifespan=lifespan)

    @app.websocket("/ws/{session_id}")
    async def websocket_session(websocket: WebSocket, session_id: str) -> None:
        """先完成首条 auth 消息，再并行处理 ping 和服务器事件。"""

        await websocket.accept()
        try:
            auth = await websocket.receive_json()
        except (ValueError, WebSocketDisconnect):
            await websocket.close(code=1008)
            return
        if not isinstance(auth, dict) or auth.get("type") != "auth" or auth.get("api_key") != api_key:
            await websocket.close(code=1008)
            return

        queue = await hub.connect(session_id)
        sender = asyncio.create_task(_sender(websocket, queue))
        try:
            while True:
                message = await websocket.receive_json()
                if isinstance(message, dict) and message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
        except WebSocketDisconnect:
            pass
        except asyncio.CancelledError:
            raise
        finally:
            sender.cancel()
            await asyncio.gather(sender, return_exceptions=True)
            await hub.disconnect(session_id, queue)

    @app.post("/sessions/{session_id}/events")
    async def publish_event(session_id: str, body: PublishRequest) -> dict[str, int]:
        """校验事件后广播；没有 WebSocket 订阅者时返回 0。"""

        count = await hub.publish(session_id, WsEvent(body.event, dict(body.data)))
        return {"receivers": count}

    return app
