"""题目 16 参考答案：内存会话分页、TTL 与查询。"""

from __future__ import annotations

from collections.abc import Callable


class SessionStore:
    """按 session_id 保存字符串消息，模拟 Redis list + expiry。"""

    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._messages: dict[str, list[str]] = {}
        self._expires: dict[str, float] = {}
        self._clock = clock or __import__("time").monotonic

    def _validate(self, session_id: str, message: str | None = None) -> None:
        if not session_id.strip() or (message is not None and not message.strip()):
            raise ValueError("session_id and message cannot be blank")

    def _purge(self, session_id: str) -> None:
        expiry = self._expires.get(session_id)
        if expiry is not None and expiry <= self._clock():
            self.delete(session_id)

    def append(self, session_id: str, message: str) -> None:
        self._validate(session_id, message)
        self._purge(session_id)
        self._messages.setdefault(session_id, []).append(message)

    def load(self, session_id: str, offset: int = 0, limit: int = 20) -> list[str]:
        if offset < 0 or limit <= 0:
            raise ValueError("offset must be >= 0 and limit must be positive")
        self._purge(session_id)
        return list(self._messages.get(session_id, [])[offset : offset + limit])

    def load_latest(self, session_id: str, limit: int = 20) -> list[str]:
        if limit <= 0:
            raise ValueError("limit must be positive")
        self._purge(session_id)
        return list(self._messages.get(session_id, [])[-limit:])

    def search(self, session_id: str, keyword: str) -> list[str]:
        self._purge(session_id)
        return [message for message in self._messages.get(session_id, []) if keyword in message]

    def set_ttl(self, session_id: str, seconds: float) -> None:
        if seconds <= 0:
            raise ValueError("seconds must be positive")
        if session_id not in self._messages:
            raise KeyError(session_id)
        self._expires[session_id] = self._clock() + seconds

    def purge_expired(self) -> None:
        for session_id in tuple(self._expires):
            self._purge(session_id)

    def count(self, session_id: str) -> int:
        self._purge(session_id)
        return len(self._messages.get(session_id, []))

    def delete(self, session_id: str) -> None:
        self._messages.pop(session_id, None)
        self._expires.pop(session_id, None)


if __name__ == "__main__":
    now = [0.0]
    store = SessionStore(lambda: now[0])
    store.append("s1", "a")
    store.append("s1", "b")
    store.set_ttl("s1", 1)
    assert store.load_latest("s1", 1) == ["b"]
    now[0] = 1
    assert store.load("s1") == []
