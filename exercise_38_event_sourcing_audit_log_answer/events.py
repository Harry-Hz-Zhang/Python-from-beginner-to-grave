"""题目 38 的事件模型和并发异常。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


class ConcurrencyError(RuntimeError):
    """事件版本冲突、断号或同 ID 内容不一致。"""


@dataclass(frozen=True)
class DomainEvent:
    """不可变领域事件；版本号在同一 aggregate 内从 1 开始递增。"""

    event_id: str
    aggregate_id: str
    event_type: str
    payload: Mapping[str, object]
    version: int
    created_at: str
