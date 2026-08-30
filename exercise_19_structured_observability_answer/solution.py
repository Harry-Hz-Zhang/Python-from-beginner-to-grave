"""题目 19 参考答案：结构化日志、ContextVar 与指标快照。"""

import logging
from contextvars import ContextVar

_context: ContextVar[dict[str, object] | None] = ContextVar("event_context", default=None)


def log_event(logger: logging.Logger, event: str, **fields: object) -> None:
    """以稳定的 key=value 格式输出 info 日志。"""

    logger.info("%s", format_event(event, **fields))


def format_event(event: str, **fields: object) -> str:
    """生成与 log_event 相同的安全文本，方便纯函数测试。"""

    merged = {**(_context.get() or {}), **fields}
    safe = {key: value for key, value in merged.items() if key.lower() not in {"secret", "token", "password"}}
    suffix = " ".join(f"{key}={value}" for key, value in safe.items())
    return f"event={event}" + (f" {suffix}" if suffix else "")


def bind_context(request_id: str, trace_id: str | None = None) -> None:
    """绑定当前异步上下文的请求标识。"""

    values: dict[str, object] = {"request_id": request_id}
    if trace_id is not None:
        values["trace_id"] = trace_id
    _context.set(values)


def clear_context() -> None:
    """清理当前上下文，避免测试或请求之间串值。"""

    _context.set({})


class EventMetrics:
    """收集事件次数和延迟样本，并返回副本快照。"""

    def __init__(self) -> None:
        self._counts: dict[str, int] = {}
        self._latencies: dict[str, list[float]] = {}

    def increment(self, event: str) -> None:
        self._counts[event] = self._counts.get(event, 0) + 1

    def observe_latency(self, event: str, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("latency cannot be negative")
        self._latencies.setdefault(event, []).append(seconds)

    def snapshot(self) -> dict[str, object]:
        return {"counts": dict(self._counts), "latencies": {key: list(value) for key, value in self._latencies.items()}}


if __name__ == "__main__":
    text = format_event("complete", user="u1", token="hidden")
    assert text == "event=complete user=u1"
    assert "token" not in text
    logger = logging.getLogger("demo")
    logger.addHandler(logging.NullHandler())
    log_event(logger, "complete", user="u1")
    assert format_event("empty") == "event=empty"
    assert format_event("x", secret="no", value=1) == "event=x value=1"
    bind_context("r1", "t1")
    assert "request_id=r1" in format_event("ctx")
    clear_context()
