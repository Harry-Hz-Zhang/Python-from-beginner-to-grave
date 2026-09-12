"""题目 35 的跨平台信号注册。"""

from __future__ import annotations

import asyncio
import signal
from collections.abc import Callable


def install_signal_handlers(loop: asyncio.AbstractEventLoop, stop_event: asyncio.Event) -> Callable[[], None]:
    """注册 SIGINT/SIGTERM，并返回可重复调用的 cleanup 函数。

    Windows、非主线程或测试事件循环可能不支持 ``add_signal_handler``；这些
    环境安全跳过注册，不能让业务启动失败。
    """

    installed: list[signal.Signals] = []

    def handler() -> None:
        """收到系统信号时只设置事件，不在 handler 中执行耗时逻辑。"""
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, handler)
        except (NotImplementedError, RuntimeError, ValueError):
            continue
        installed.append(sig)

    cleaned = False

    def cleanup() -> None:
        """移除已安装 handler；重复调用不会抛异常。"""

        nonlocal cleaned
        if cleaned:
            return
        cleaned = True
        for sig in installed:
            try:
                loop.remove_signal_handler(sig)
            except (NotImplementedError, RuntimeError, ValueError):
                pass

    return cleanup
