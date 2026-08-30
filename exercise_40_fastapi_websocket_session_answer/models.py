"""题目 40 的 WebSocket 事件模型。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

EventName = Literal["token", "tool", "summary", "error"]


@dataclass(frozen=True)
class WsEvent:
    """服务器广播给客户端的事件；鉴权信息永远不放进 data。"""

    event: EventName
    data: dict[str, object]
