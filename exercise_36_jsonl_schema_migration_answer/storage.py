"""题目 36 的 JSONL 文件读写。"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path

try:
    from .codec import parse_event, serialize_event
    from .models import AgentEventV1, AgentEventV2, EventFormatError
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from codec import parse_event, serialize_event
    from models import AgentEventV1, AgentEventV2, EventFormatError


def read_jsonl(path: Path) -> Iterator[AgentEventV2]:
    """逐行读取 JSONL，坏行带上行号后再抛出。

    函数是生成器，调用者只消费当前行，不会因为大文件而把所有历史一次性
    加载到内存中。
    """

    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            try:
                yield parse_event(line.rstrip("\n"))
            except EventFormatError as error:
                raise EventFormatError(f"line {line_number}: {error}") from error


def write_jsonl(path: Path, events: Iterable[AgentEventV1 | AgentEventV2]) -> None:
    """先写同目录临时文件，成功后用 ``os.replace`` 原子替换目标文件。

    如果迭代事件或写入过程中出错，旧文件仍然存在；临时文件会在 finally
    中清理。这是比直接 ``path.open('w')`` 更安全的持久化流程。
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as temporary:
            temporary_name = temporary.name
            for event in events:
                temporary.write(serialize_event(event))
                temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, path)
        temporary_name = None
    finally:
        if temporary_name is not None:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
