"""题目 26 参考答案：尾部截断与历史拼接。"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Message:
    role: str
    content: str


def keep_tail(text: str, max_chars: int) -> str:
    """保留文本末尾 max_chars 个字符。"""

    if max_chars < 0:
        raise ValueError("max_chars must be non-negative")
    if max_chars == 0:
        return ""
    return text if len(text) <= max_chars else text[-max_chars:]


def compress_history(parts: Iterable[str], max_chars: int) -> str:
    """用换行拼接多段历史后截断。"""

    return keep_tail("\n".join(parts), max_chars)


def compress_messages(messages: Iterable[Message], max_chars: int) -> list[Message]:
    """保留 system 与尾部消息，超预算时插入摘要标记。"""

    if max_chars < 0:
        raise ValueError("max_chars must be non-negative")
    values = list(messages)
    if any(message.role not in {"system", "user", "assistant"} for message in values):
        raise ValueError("invalid role")
    system = [message for message in values if message.role == "system"][:1]
    tail = [message for message in values if message.role != "system"]
    result = system + tail
    while sum(len(item.content) for item in result) > max_chars and len(result) > len(system) + 1:
        result.pop(len(system))
    omitted = len(values) - len(result)
    return system + ([Message("assistant", f"[...{omitted} messages omitted...]")] if omitted else []) + result[len(system):]


def message_text(messages: Iterable[Message]) -> str:
    """把消息转换为调试/日志文本。"""

    return "\n".join(f"{message.role}: {message.content}" for message in messages)


if __name__ == "__main__":
    assert keep_tail("abcdef", 3) == "def"
    assert compress_history(["用户:a", "助手:b"], 5) == "\n助手:b"
    assert keep_tail("abc", 0) == ""
    assert compress_history([], 4) == ""
    try:
        keep_tail("x", -1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative limit should fail")

    assert compress_history(["a", "b", "c"], 3) == "b\nc"
