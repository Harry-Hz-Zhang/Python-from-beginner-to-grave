"""题目 38 参考答案包：事件模型、存储、聚合和审计各司其职。"""

from .aggregate import PlanAggregate
from .audit import to_audit_record
from .events import ConcurrencyError, DomainEvent
from .solution import replay_status
from .store import EventStore

__all__ = ["ConcurrencyError", "DomainEvent", "EventStore", "PlanAggregate", "replay_status", "to_audit_record"]
