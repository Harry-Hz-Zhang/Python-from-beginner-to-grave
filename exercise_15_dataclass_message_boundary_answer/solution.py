"""题目 15 参考答案：不可变消息、严格 JSON 与历史合并。"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class Message:
    role: str
    content: str
    sequence: int

    def __post_init__(self) -> None:
        if not isinstance(self.role, str) or not self.role.strip() or not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("role and content cannot be blank")
        if self.sequence < 0:
            raise ValueError("sequence cannot be negative")

    def to_dict(self) -> dict[str, object]:
        """转换成适合 JSON 的普通字典。"""

        return {"role": self.role, "content": self.content, "sequence": self.sequence}

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> Message:
        """严格检查字段后重新构造。"""

        if set(value) != {"role", "content", "sequence"}:
            raise ValueError("invalid message fields")
        if not isinstance(value["role"], str) or not isinstance(value["content"], str) or not isinstance(value["sequence"], int):
            raise ValueError("invalid message types")
        return cls(value["role"], value["content"], value["sequence"])

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_json(cls, raw: str) -> Message:
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as error:
            raise ValueError("invalid message JSON") from error
        if not isinstance(value, dict):
            raise ValueError("message JSON must be object")
        return cls.from_dict(value)

    def redacted(self) -> Message:
        """隐藏内容中的 token/secret，不修改原消息。"""

        content = re.sub(r"(?i)(token|secret)\s*[=:]\s*\S+", r"\1=[REDACTED]", self.content)
        return replace(self, content=content)


def merge_history(messages: Iterable[Message], max_items: int) -> list[Message]:
    """按 sequence 去重，保留最后 max_items 条。"""

    if max_items < 0:
        raise ValueError("max_items must be non-negative")
    unique = {message.sequence: message for message in messages}
    return sorted(unique.values(), key=lambda message: message.sequence)[-max_items:] if max_items else []


if __name__ == "__main__":
    message = Message("user", "token=hidden 你好", 0)
    assert Message.from_json(message.to_json()) == message
    assert "hidden" not in message.redacted().content
    assert merge_history([message, Message("assistant", "ok", 1)], 1)[0].sequence == 1
