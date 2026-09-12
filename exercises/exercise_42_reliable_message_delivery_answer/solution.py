"""题目 42 参考答案：最小可测试 Outbox。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from enum import StrEnum


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    DEAD = "dead"


@dataclass(frozen=True, slots=True)
class OutboxMessage:
    message_id: str
    topic: str
    payload: dict[str, object]
    attempts: int = 0
    available_at: float = 0.0
    status: DeliveryStatus = DeliveryStatus.PENDING
    last_error: str | None = None


class OutboxStore:
    """内存 outbox；字典插入顺序就是消息顺序。"""

    def __init__(self) -> None:
        self._messages: dict[str, OutboxMessage] = {}

    def add(self, message: OutboxMessage) -> bool:
        if not message.message_id.strip() or not message.topic.strip():
            raise ValueError("message_id and topic are required")
        if message.message_id in self._messages:
            return False
        self._messages[message.message_id] = replace(message, payload=dict(message.payload))
        return True

    def get(self, message_id: str) -> OutboxMessage | None:
        message = self._messages.get(message_id)
        return None if message is None else replace(message, payload=dict(message.payload))

    def pending(self, now: float, limit: int = 100) -> tuple[OutboxMessage, ...]:
        if limit <= 0:
            raise ValueError("limit must be positive")
        values = (m for m in self._messages.values() if m.status is DeliveryStatus.PENDING and m.available_at <= now)
        return tuple(replace(m, payload=dict(m.payload)) for m in list(values)[:limit])

    def mark_sent(self, message_id: str) -> None:
        message = self._messages[message_id]
        if message.status is DeliveryStatus.SENT:
            return
        if message.status is not DeliveryStatus.PENDING:
            raise ValueError("message is not pending")
        self._messages[message_id] = replace(message, status=DeliveryStatus.SENT, payload=dict(message.payload))

    def mark_failed(
        self, message_id: str, *, now: float, error: str, max_attempts: int = 3, base_delay: float = 1.0
    ) -> DeliveryStatus:
        if max_attempts < 1 or base_delay < 0:
            raise ValueError("invalid retry policy")
        message = self._messages[message_id]
        attempts = message.attempts + 1
        status = DeliveryStatus.DEAD if attempts >= max_attempts else DeliveryStatus.PENDING
        updated = replace(
            message,
            attempts=attempts,
            status=status,
            available_at=now + base_delay * 2 ** (attempts - 1),
            last_error=str(error)[:256],
            payload=dict(message.payload),
        )
        self._messages[message_id] = updated
        return status

    def dead_letters(self) -> tuple[OutboxMessage, ...]:
        """返回 DEAD 消息副本，供人工补偿或导出。"""

        return tuple(replace(message, payload=dict(message.payload)) for message in self._messages.values() if message.status is DeliveryStatus.DEAD)


class DeliveryWorker:
    """逐条发布；失败只影响当前消息。"""

    def __init__(
        self,
        store: OutboxStore,
        publisher: Callable[[str, str, dict[str, object]], Awaitable[None]],
        *,
        clock: Callable[[], float],
    ) -> None:
        self.store, self.publisher, self.clock = store, publisher, clock

    async def run_once(self, limit: int = 100) -> int:
        delivered = 0
        for message in self.store.pending(self.clock(), limit):
            try:
                await self.publisher(message.message_id, message.topic, dict(message.payload))
            except asyncio.CancelledError:
                raise
            except Exception as error:  # noqa: BLE001
                self.store.mark_failed(message.message_id, now=self.clock(), error=str(error))
            else:
                self.store.mark_sent(message.message_id)
                delivered += 1
        return delivered


async def _demo_async() -> None:
    store = OutboxStore()
    store.add(OutboxMessage("m1", "events", {"x": 1}))
    seen: list[str] = []

    async def publish(message_id: str, topic: str, payload: dict[str, object]) -> None:
        seen.append(message_id)

    assert await DeliveryWorker(store, publish, clock=lambda: 0.0).run_once() == 1
    assert seen == ["m1"]


if __name__ == "__main__":
    asyncio.run(_demo_async())
