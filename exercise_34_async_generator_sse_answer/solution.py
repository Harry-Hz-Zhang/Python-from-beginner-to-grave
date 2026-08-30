"""题目 34 参考答案：单个 SSE 事件。"""

from collections.abc import AsyncIterator


async def one_event(event: str, data: str) -> AsyncIterator[str]:
    if "\n" in event or "\n" in data:
        raise ValueError("event and data cannot contain newline")
    yield f"event: {event}\ndata: {data}\n\n"


async def events(values: list[tuple[str, str]]) -> AsyncIterator[str]:
    """依次编码多条事件，复用单事件校验。"""

    for event, data in values:
        async for encoded in one_event(event, data):
            yield encoded


async def stream_events(values: list[tuple[str, str]], heartbeat: str | None = None) -> AsyncIterator[str]:
    """依次发送事件，可在事件间插入 heartbeat。"""

    for index, (event, data) in enumerate(values):
        if heartbeat is not None and index:
            yield f": {heartbeat}\n\n"
        async for encoded in one_event(event, data):
            yield encoded


async def collect_events(values: list[tuple[str, str]], heartbeat: str | None = None) -> list[str]:
    """测试/适配器辅助：收集异步流为列表。"""

    return [item async for item in stream_events(values, heartbeat)]


def encode_event(event: str, data: str, event_id: str | None = None) -> str:
    """同步辅助函数，支持多行 data 和可选 id。"""

    if "\n" in event or "\r" in event or "\r" in data:
        raise ValueError("event and data cannot contain newline")
    lines = [f"event: {event}"]
    if event_id is not None:
        lines.append(f"id: {event_id}")
    lines.extend(f"data: {line}" for line in data.split("\n"))
    return "\n".join(lines) + "\n\n"


async def _demo() -> None:
    result = [item async for item in events([("a", "1"), ("b", "2")])]
    assert result == ["event: a\ndata: 1\n\n", "event: b\ndata: 2\n\n"]

    try:
        async for _ in one_event("bad\n", "x"):
            pass
    except ValueError:
        pass
    else:
        raise AssertionError("newline should fail")
