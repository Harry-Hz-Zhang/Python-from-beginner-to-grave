"""题目 36 的 JSON 编解码与 schema migration。"""

from __future__ import annotations

import json
from collections.abc import Mapping

try:  # 允许作为包导入，也允许在答案目录直接运行 solution.py。
    from .models import AgentEventV1, AgentEventV2, EventFormatError
except ImportError:  # pragma: no cover - 仅用于直接脚本运行
    from models import AgentEventV1, AgentEventV2, EventFormatError

_REQUIRED_FIELDS = ("event_id", "session_id", "kind", "payload", "created_at")


def serialize_event(event: AgentEventV1 | AgentEventV2) -> str:
    """把事件编码成稳定的单行 JSON。

    ``sort_keys=True`` 让测试、日志 diff 和 hash 结果稳定；``ensure_ascii=False``
    保留中文，避免把可读文本写成 ``\\uXXXX`` 转义。
    """

    if isinstance(event, AgentEventV1):
        values: dict[str, object] = {
            "created_at": event.created_at,
            "event_id": event.event_id,
            "kind": event.kind,
            "payload": dict(event.payload),
            "schema_version": 1,
            "session_id": event.session_id,
        }
    elif isinstance(event, AgentEventV2):
        values = {
            "created_at": event.created_at,
            "event_id": event.event_id,
            "kind": event.kind,
            "payload": dict(event.payload),
            "schema_version": event.schema_version,
            "session_id": event.session_id,
            "trace_id": event.trace_id,
        }
    else:
        raise TypeError(f"unsupported event type: {type(event).__name__}")
    return json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _mapping(value: object) -> Mapping[str, object]:
    """把 ``json.loads`` 的不可信返回值收窄成字符串键映射。"""

    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise EventFormatError("event must be a JSON object")
    return value


def _required_text(values: Mapping[str, object], name: str) -> str:
    """读取必填字符串字段，并统一生成可理解的格式异常。"""

    value = values.get(name)
    if not isinstance(value, str) or not value:
        raise EventFormatError(f"missing or invalid field: {name}")
    return value


def parse_event(line: str) -> AgentEventV2:
    """解析 V1/V2 JSON，并把 V1 迁移成统一的 V2 对象。"""

    try:
        raw: object = json.loads(line)
    except json.JSONDecodeError as error:
        raise EventFormatError("invalid JSON") from error
    values = _mapping(raw)
    version = values.get("schema_version", 1)
    if isinstance(version, bool) or not isinstance(version, int) or version not in {1, 2}:
        raise EventFormatError(f"unsupported schema_version: {version!r}")
    for name in _REQUIRED_FIELDS:
        if name not in values:
            raise EventFormatError(f"missing field: {name}")
    payload_value = values["payload"]
    if not isinstance(payload_value, dict) or not all(isinstance(key, str) for key in payload_value):
        raise EventFormatError("payload must be an object")
    trace_id = values.get("trace_id")
    if version == 2 and trace_id is not None and not isinstance(trace_id, str):
        raise EventFormatError("trace_id must be a string or null")
    return AgentEventV2(
        event_id=_required_text(values, "event_id"),
        session_id=_required_text(values, "session_id"),
        kind=_required_text(values, "kind"),
        payload=payload_value,
        created_at=_required_text(values, "created_at"),
        schema_version=2,
        trace_id=trace_id if isinstance(trace_id, str) else None,
    )
