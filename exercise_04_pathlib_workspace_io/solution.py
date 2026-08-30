import os
import tempfile
from collections.abc import Iterable
from pathlib import Path


def read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def  write_text(path: str | Path, text: str) -> None:
    Path(path).write_text(text, encoding="utf-8")


def append_text(path: str | Path, text: str) -> None:
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(text)


def ensure_within(root: str | Path, candidate: str | Path) -> Path:
    base = Path(root).resolve()
    target_ = Path(candidate)
    target = (base / target_).resolve() if not target_.is_absolute() else target_.resolve()

    try:
        target.relative_to(base)
    except ValueError as e:
        raise ValueError("path escapes workspace") from e
    return target


def atomic_write_text(path: str | Path, text: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)

    try:
        with os.fdopen(fd, "w", encoding="utf_8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, target)
    except ValueError as e:
        try:
            os.ulink(temp)
        except FileNotFoundError:
            ...
        raise

def read_lines(path: str | Path, *, skip_empty: bool = False) -> Iterable[str]:
    lines = read_text(path).splitlines()
    return [line for line in lines if line.strip()] if skip_empty else lines

