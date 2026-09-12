"""题目 38 的脱敏审计记录。"""

from __future__ import annotations

from collections.abc import Mapping

try:
    from .events import DomainEvent
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from events import DomainEvent

_SENSITIVE_NAMES = {"token", "password", "authorization", "cookie", "api_key", "secret", "user_input"}


def _redact(value: object) -> object:
    """递归复制 payload，并替换敏感键；不修改原始事件。"""

    if isinstance(value, Mapping):
        return {
            str(key): "***" if str(key).lower() in _SENSITIVE_NAMES else _redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact(item) for item in value)
    return value


def to_audit_record(event: DomainEvent) -> dict[str, object]:
    """构造可写入审计系统的扁平记录，不泄露 token 或完整用户输入。"""

    return {
        "event_id": event.event_id,
        "aggregate_id": event.aggregate_id,
        "event_type": event.event_type,
        "version": event.version,
        "created_at": event.created_at,
        "payload": _redact(event.payload),
    }
