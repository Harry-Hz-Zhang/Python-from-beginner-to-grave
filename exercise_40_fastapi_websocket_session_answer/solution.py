"""题目 40 参考答案入口。"""

try:
    from .app import create_app
    from .hub import SessionHub
    from .models import EventName, WsEvent
except ImportError:  # pragma: no cover - 允许 python solution.py
    from app import create_app
    from hub import SessionHub
    from models import EventName, WsEvent

__all__ = ["EventName", "SessionHub", "WsEvent", "create_app"]


def event_payload(event: str, data: dict[str, object]) -> WsEvent:
    """统一构造并校验 WebSocket 事件，避免路由重复拼字典。"""

    if event not in {"token", "tool", "summary", "error"}:
        raise ValueError("unknown event")
    return WsEvent(event, dict(data))  # type: ignore[arg-type]


def demo() -> None:
    """确认入口导出完成；WebSocket 行为应通过 TestClient 验收。"""

    assert callable(create_app)


if __name__ == "__main__":
    demo()
