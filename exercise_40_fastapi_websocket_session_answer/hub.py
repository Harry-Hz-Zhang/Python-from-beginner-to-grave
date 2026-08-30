"""题目 40 的多连接 SessionHub。"""

from __future__ import annotations

import asyncio
from typing import cast

try:
    from .models import WsEvent
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from models import WsEvent


class SessionHub:
    """一个 session 对应多个独立队列，慢连接不会阻塞其他连接。"""

    def __init__(self) -> None:
        self._queues: dict[str, set[asyncio.Queue[WsEvent | None]]] = {}

    async def connect(self, session_id: str) -> asyncio.Queue[WsEvent]:
        """创建并登记一个无界队列；队列由该连接专属消费。"""

        if not session_id:
            raise ValueError("session_id is required")
        queue: asyncio.Queue[WsEvent | None] = asyncio.Queue()
        self._queues.setdefault(session_id, set()).add(queue)
        return cast(asyncio.Queue[WsEvent], queue)

    async def disconnect(self, session_id: str, queue: asyncio.Queue[WsEvent]) -> None:
        """移除连接；没有订阅者时删除 session 索引。"""

        queues = self._queues.get(session_id)
        if queues is None:
            return
        queues.discard(cast(asyncio.Queue[WsEvent | None], queue))
        if not queues:
            self._queues.pop(session_id, None)

    async def publish(self, session_id: str, event: WsEvent) -> int:
        """把事件非阻塞地放入所有订阅队列，并返回接收者数量。"""

        queues = tuple(self._queues.get(session_id, ()))
        for queue in queues:
            queue.put_nowait(event)
        return len(queues)

    async def close(self) -> None:
        """向所有发送循环投递哨兵，供应用 shutdown 清理。"""

        for queues in tuple(self._queues.values()):
            for queue in queues:
                queue.put_nowait(None)
        self._queues.clear()
