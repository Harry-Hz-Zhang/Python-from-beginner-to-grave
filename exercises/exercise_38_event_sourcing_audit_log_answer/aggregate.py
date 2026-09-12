"""题目 38 的 PlanAggregate 状态重放。"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime

try:
    from .events import ConcurrencyError, DomainEvent
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from events import ConcurrencyError, DomainEvent


class PlanAggregate:
    """只通过 apply 重建状态，只通过 start/complete 生成新事件。

    ``_started_tasks`` 和 ``_version`` 是重放所需的内部技术状态，业务方只
    读取题面要求的 status、completed_tasks、revision_count。
    """

    def __init__(self, aggregate_id: str, status: str = "PENDING") -> None:
        if not aggregate_id:
            raise ValueError("aggregate_id is required")
        self.aggregate_id = aggregate_id
        self.status = status
        self.completed_tasks: set[str] = set()
        self.revision_count = 0
        self._started_tasks: set[str] = set()
        self._version = 0

    @property
    def version(self) -> int:
        """返回当前已经 apply 的最后版本。"""

        return self._version

    def apply(self, event: DomainEvent) -> None:
        """按事件类型更新状态，并拒绝乱序或未知事件。"""

        if event.aggregate_id != self.aggregate_id:
            raise ValueError("event belongs to another aggregate")
        if event.version != self._version + 1:
            raise ConcurrencyError(f"expected version {self._version + 1}, got {event.version}")
        task_id = event.payload.get("task_id")
        if event.event_type == "TASK_STARTED":
            if not isinstance(task_id, str) or not task_id:
                raise ValueError("TASK_STARTED requires task_id")
            self._started_tasks.add(task_id)
            self.status = "RUNNING"
        elif event.event_type == "TASK_COMPLETED":
            if not isinstance(task_id, str) or task_id not in self._started_tasks:
                raise ValueError("TASK_COMPLETED requires a started task")
            if task_id in self.completed_tasks:
                raise ValueError("task already completed")
            self.completed_tasks.add(task_id)
            self.status = "COMPLETED"
        elif event.event_type == "TASK_FAILED":
            if not isinstance(task_id, str) or not task_id:
                raise ValueError("TASK_FAILED requires task_id")
            self.status = "FAILED"
        elif event.event_type == "REVISION_REQUESTED":
            self.revision_count += 1
            self.status = "RUNNING"
        else:
            raise ValueError(f"unknown event type: {event.event_type}")
        self._version = event.version

    @classmethod
    def rehydrate(cls, events: Iterable[DomainEvent]) -> PlanAggregate:
        """从连续事件流重建聚合；空流没有办法推断 aggregate_id。"""

        sequence = tuple(events)
        if not sequence:
            raise ValueError("cannot rehydrate from empty events")
        aggregate = cls(sequence[0].aggregate_id)
        for event in sorted(sequence, key=lambda item: item.version):
            aggregate.apply(event)
        return aggregate

    def _new_event(self, event_type: str, task_id: str) -> DomainEvent:
        """生成下一个版本的事件，不修改当前状态。"""

        if not task_id.strip():
            raise ValueError("task_id cannot be blank")
        return DomainEvent(
            event_id=f"{self.aggregate_id}:{self._version + 1}:{event_type}:{task_id}",
            aggregate_id=self.aggregate_id,
            event_type=event_type,
            payload={"task_id": task_id},
            version=self._version + 1,
            created_at=datetime.now(UTC).isoformat(),
        )

    def start_task(self, task_id: str) -> DomainEvent:
        """生成 TASK_STARTED；事件需由外层 append 后再 apply。"""

        if task_id in self._started_tasks:
            raise ValueError("task already started")
        return self._new_event("TASK_STARTED", task_id)

    def complete_task(self, task_id: str) -> DomainEvent:
        """生成 TASK_COMPLETED；未开始或重复完成都会被拒绝。"""

        if task_id not in self._started_tasks:
            raise ValueError("task has not started")
        if task_id in self.completed_tasks:
            raise ValueError("task already completed")
        return self._new_event("TASK_COMPLETED", task_id)
