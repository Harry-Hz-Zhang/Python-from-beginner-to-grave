"""会话短期记忆：只保存可序列化的角色和文本。"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable


class SessionMemory:
    """进程内会话存储，接口刻意接近 Redis/MemOS adapter。"""

    def __init__(self) -> None:
        self._sessions: dict[str, list[dict[str, str]]] = {}
        self._lock = asyncio.Lock()
        self._closed = False

    def _check_open(self) -> None:
        if self._closed:
            raise RuntimeError("session memory is closed")

    @staticmethod
    def _check_text(session_id: str, content: str) -> None:
        if not session_id.strip() or not content.strip():
            raise ValueError("session_id and content cannot be blank")

    async def load(self, session_id: str, limit: int = 6) -> tuple[dict[str, str], ...]:
        """读取最近 limit 条消息并返回深度足够的副本。"""

        self._check_open()
        if not session_id.strip():
            raise ValueError("session_id cannot be blank")
        if limit <= 0:
            raise ValueError("limit must be positive")
        async with self._lock:
            return tuple(dict(item) for item in self._sessions.get(session_id, [])[-limit:])

    async def append(self, session_id: str, role: str, content: str) -> None:
        """追加一条消息，禁止保存空白或未知角色。"""

        self._check_open()
        self._check_text(session_id, content)
        if role not in {"user", "assistant", "tool"}:
            raise ValueError("unsupported message role")
        async with self._lock:
            self._sessions.setdefault(session_id, []).append({"role": role, "content": content})

    async def extend(self, session_id: str, messages: Iterable[dict[str, str]]) -> None:
        """批量追加，复用单条校验。"""

        for message in messages:
            await self.append(session_id, message["role"], message["content"])

    async def clear(self, session_id: str | None = None) -> None:
        """清除单个会话或全部会话。"""

        self._check_open()
        if session_id is not None and not session_id.strip():
            raise ValueError("session_id cannot be blank")
        async with self._lock:
            self._sessions.clear() if session_id is None else self._sessions.pop(session_id, None)

    async def close(self) -> None:
        """关闭存储并释放进程内数据。"""

        async with self._lock:
            self._closed = True
            self._sessions.clear()

    @property
    def closed(self) -> bool:
        return self._closed
