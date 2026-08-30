"""题目 36 的领域模型。

把数据类单独放在本文件，调用方只依赖稳定的数据结构，不需要知道 JSON
字段如何编码。这是工程中常见的“模型层”和“序列化层”分离。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


class EventFormatError(ValueError):
    """输入不是支持的事件格式。"""


@dataclass(frozen=True)
class AgentEventV1:
    """第一版事件；没有 trace_id，序列化时补 schema_version=1。"""

    event_id: str
    session_id: str
    kind: str
    payload: Mapping[str, object]
    created_at: str


@dataclass(frozen=True)
class AgentEventV2:
    """第二版事件；新增 schema_version 和可选 trace_id。"""

    event_id: str
    session_id: str
    kind: str
    payload: Mapping[str, object]
    created_at: str
    schema_version: int = 2
    trace_id: str | None = None
