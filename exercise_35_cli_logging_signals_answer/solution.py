"""题目 35 参考答案入口，兼容 ``from solution import ...`` 的练习写法。"""

from __future__ import annotations

import asyncio

try:
    from .cli import build_parser, main, parse_args
    from .settings import Settings
    from .signals import install_signal_handlers
    from .worker import Worker
except ImportError:  # pragma: no cover - 允许 python solution.py
    from cli import build_parser, main, parse_args
    from settings import Settings
    from signals import install_signal_handlers
    from worker import Worker

__all__ = ["Settings", "Worker", "build_parser", "install_signal_handlers", "main", "parse_args"]


def parse_demo(argv: list[str]) -> tuple[str, int, bool]:
    """把 Settings 转为适合展示的普通元组，保持 CLI 层和业务层分离。"""

    settings = parse_args(argv)
    return settings.session_id, settings.limit, settings.json_output


if __name__ == "__main__":
    assert parse_demo(["--session-id", "demo"]) == ("demo", 10, False)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
