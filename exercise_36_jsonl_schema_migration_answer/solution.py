"""题目 36 参考答案入口。

运行 ``python -m exercise_36_jsonl_schema_migration_answer.solution`` 可执行
一个极小自检；正常练习时也可以直接从本文件导入全部公开对象。
"""

from __future__ import annotations

import tempfile
from pathlib import Path

try:
    from .codec import parse_event, serialize_event
    from .models import AgentEventV1, AgentEventV2, EventFormatError
    from .storage import read_jsonl, write_jsonl
except ImportError:  # pragma: no cover - 允许 python solution.py
    from codec import parse_event, serialize_event
    from models import AgentEventV1, AgentEventV2, EventFormatError
    from storage import read_jsonl, write_jsonl

__all__ = [
    "AgentEventV1",
    "AgentEventV2",
    "EventFormatError",
    "parse_event",
    "read_jsonl",
    "serialize_event",
    "write_jsonl",
]


def validate_stream(path: str | Path) -> int:
    """惰性扫描 JSONL，返回合法事件数，错误保留行号。"""

    count = 0
    for _event in read_jsonl(path):
        count += 1
    return count


def demo() -> None:
    """用断言验证 V1 序列化、迁移和文件读写主链路。"""

    event = AgentEventV1("e1", "s1", "token", {"text": "你好"}, "2026-01-01T00:00:00Z")
    assert parse_event(serialize_event(event)).trace_id is None
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "events.jsonl"
        write_jsonl(path, [event, AgentEventV2("e2", "s1", "done", {}, event.created_at, trace_id="t1")])
        assert len(tuple(read_jsonl(path))) == 2


if __name__ == "__main__":
    demo()
