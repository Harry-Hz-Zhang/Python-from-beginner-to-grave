"""题目 38 参考答案入口。"""

from __future__ import annotations

try:
    from .aggregate import PlanAggregate
    from .audit import to_audit_record
    from .events import ConcurrencyError, DomainEvent
    from .store import EventStore
except ImportError:  # pragma: no cover - 允许 python solution.py
    from aggregate import PlanAggregate
    from audit import to_audit_record
    from events import ConcurrencyError, DomainEvent
    from store import EventStore

__all__ = ["ConcurrencyError", "DomainEvent", "EventStore", "PlanAggregate", "to_audit_record"]


def replay_status(events: tuple[DomainEvent, ...]) -> dict[str, object]:
    """重放事件并返回适合快照的基础状态。"""

    aggregate_id = events[0].aggregate_id if events else ""
    aggregate = PlanAggregate.rehydrate(events) if events else PlanAggregate(aggregate_id)
    return {"status": aggregate.status, "completed_tasks": tuple(sorted(aggregate.completed_tasks)), "revision_count": aggregate.revision_count}


def demo() -> None:
    """验证生成事件、存储、重放和审计脱敏。"""

    aggregate = PlanAggregate("plan-1")
    started = aggregate.start_task("T1")
    aggregate.apply(started)
    completed = aggregate.complete_task("T1")
    store = EventStore()
    store.append(started)
    store.append(completed)
    restored = PlanAggregate.rehydrate(store.load("plan-1"))
    assert restored.completed_tasks == {"T1"}
    assert to_audit_record(DomainEvent("e", "p", "X", {"token": "hidden"}, 1, "now"))["payload"] == {"token": "***"}


if __name__ == "__main__":
    demo()
