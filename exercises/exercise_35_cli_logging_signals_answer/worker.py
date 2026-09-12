"""题目 35 的异步 worker。"""

from __future__ import annotations

import asyncio
import logging


class Worker:
    """可被 stop_event 中止的异步 worker。"""

    def __init__(self, session_id: str, limit: int) -> None:
        self.session_id = session_id
        self.limit = limit
        self.logger = logging.getLogger("exercise.worker")

    async def run(self, stop_event: asyncio.Event) -> int:
        """逐项处理直到达到 limit 或收到停止信号。"""

        processed = 0
        while processed < self.limit and not stop_event.is_set():
            processed += 1
            self.logger.info("processed session=%s index=%s", self.session_id, processed)
            # 让出事件循环，使测试或 signal handler 有机会设置 stop_event。
            await asyncio.sleep(0)
        return processed
