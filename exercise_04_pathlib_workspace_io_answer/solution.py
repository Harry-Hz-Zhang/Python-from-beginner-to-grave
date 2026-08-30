"""题目 04 参考答案：UTF-8 文件、工作区沙箱与原子写。"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path


def read_text(path: str | Path) -> str:
    """读取 UTF-8 文本，底层文件异常原样传播。"""

    return Path(path).read_text(encoding="utf-8")


def write_text(path: str | Path, content: str) -> None:
    """覆盖写入 UTF-8 文本。"""

    Path(path).write_text(content, encoding="utf-8")


def append_text(path: str | Path, content: str) -> None:
    """以追加模式写入连续日志。"""

    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(content)


def ensure_within(root: str | Path, candidate: str | Path) -> Path:
    """解析 candidate，并拒绝工作区外的路径。"""

    base = Path(root).resolve()
    target_path = Path(candidate)
    target = (base / target_path).resolve() if not target_path.is_absolute() else target_path.resolve()
    try:
        target.relative_to(base)
    except ValueError as error:
        raise ValueError("path escapes workspace") from error
    return target


def atomic_write_text(path: str | Path, content: str) -> None:
    """同目录临时文件写入成功后再原子替换目标。"""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def read_lines(path: str | Path, *, skip_empty: bool = False) -> list[str]:
    """读取不含换行符的行，可选跳过空白行。"""

    lines = read_text(path).splitlines()
    return [line for line in lines if line.strip()] if skip_empty else lines


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        root = Path(directory)
        path = ensure_within(root, "nested/config.txt")
        atomic_write_text(path, "你好\n\nworld")
        assert read_lines(path, skip_empty=True) == ["你好", "world"]
        append_text(path, "!")
        assert read_text(path).endswith("!")
        try:
            ensure_within(root, "../outside")
        except ValueError:
            pass
        else:
            raise AssertionError("workspace escape should fail")
