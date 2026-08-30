"""题目 35 的 argparse 和异步 main。"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from collections.abc import Sequence

try:
    from .settings import Settings
    from .signals import install_signal_handlers
    from .worker import Worker
except ImportError:  # pragma: no cover - 直接脚本运行兼容
    from settings import Settings
    from signals import install_signal_handlers
    from worker import Worker


def build_parser() -> argparse.ArgumentParser:
    """创建参数解析器；导入模块时不读取 ``sys.argv``。"""

    parser = argparse.ArgumentParser(description="run an agent worker")
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", dest="json_output", action="store_true")
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser


def parse_args(argv: Sequence[str]) -> Settings:
    """解析并校验显式传入的参数序列。"""

    namespace = build_parser().parse_args(list(argv))
    if not 1 <= namespace.limit <= 100 or namespace.timeout <= 0:
        raise ValueError("limit must be 1..100 and timeout positive")
    return Settings(namespace.session_id, namespace.limit, namespace.verbose, namespace.json_output, namespace.timeout)


async def main(argv: Sequence[str] | None = None) -> int:
    """运行 worker 并把业务成功/失败转换为 shell exit code。"""

    try:
        settings = parse_args(sys.argv[1:] if argv is None else argv)
        logging.basicConfig(level=logging.DEBUG if settings.verbose else logging.INFO)
        stop_event = asyncio.Event()
        cleanup = install_signal_handlers(asyncio.get_running_loop(), stop_event)
        try:
            count = await asyncio.wait_for(Worker(settings.session_id, settings.limit).run(stop_event), settings.timeout)
        finally:
            cleanup()
        if settings.json_output:
            print(json.dumps({"session_id": settings.session_id, "processed": count}, ensure_ascii=False))
        return 0
    except SystemExit:
        raise
    except Exception as error:  # noqa: BLE001 - CLI 顶层统一返回 1
        logging.getLogger(__name__).error("worker failed: %s", error)
        return 1
