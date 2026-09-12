"""题目 38 的内存 EventStore。"""

from __future__ import annotations

import threading
from collections.abc import Iterable

try:
    from .events import ConcurrencyError, DomainEvent
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from events import ConcurrencyError, DomainEvent


class EventStore:
    """按聚合保存事件，并用单锁保证 append 的版本检查与写入原子化。"""

    def __init__(self) -> None:
        self._events: dict[str, list[DomainEvent]] = {}
        self._by_id: dict[str, DomainEvent] = {}
        self._lock = threading.Lock()

    def append(self, event: DomainEvent) -> None:
        """追加事件；重复同一 event_id 且内容相同视为幂等成功。"""

        if event.version < 1:
            raise ConcurrencyError("version must start at 1")
        with self._lock:
            existing = self._by_id.get(event.event_id)
            if existing is not None:
                if existing != event:
                    raise ConcurrencyError("event_id already contains different event")
                return
            history = self._events.setdefault(event.aggregate_id, [])
            expected = len(history) + 1
            if event.version != expected:
                raise ConcurrencyError(f"expected version {expected}, got {event.version}")
            history.append(event)
            self._by_id[event.event_id] = event

    def append_all(self, events: Iterable[DomainEvent]) -> None:
        """按给定顺序追加一批事件，便于示例和测试复用。"""

        for event in events:
            self.append(event)

    def load(self, aggregate_id: str, after_version: int = 0) -> tuple[DomainEvent, ...]:
        """返回指定版本之后的稳定快照。"""

        if after_version < 0:
            raise ValueError("after_version must be non-negative")
        with self._lock:
            return tuple(event for event in self._events.get(aggregate_id, ()) if event.version > after_version)
