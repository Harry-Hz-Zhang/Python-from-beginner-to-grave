"""题目 08 参考答案：Queue 收集与可取消 worker pool。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable


async def collect(items: Iterable[str]) -> list[str]:
    """把消息放入队列再按顺序取出。"""

    queue: asyncio.Queue[str | None] = asyncio.Queue()
    for item in items:
        await queue.put(item)
    await queue.put(None)

    result: list[str] = []

    while (item := await queue.get()) is not None:
        result.append(item)
        queue.task_done()
    queue.task_done()
    await queue.join()
    return result


async def collect_batches(items: Iterable[str], batch_size: int = 2) -> list[list[str]]:
    """按固定大小从队列取出批次。"""

    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    values = list(items)
    return [values[index : index + batch_size] for index in range(0, len(values), batch_size)]


async def process_queue(
    items: Iterable[str],
    handler: Callable[[str], Awaitable[str]],
    workers: int = 2,
    queue_size: int = 0,
) -> list[str]:
    """使用有界队列和 sentinel 并行处理，结果恢复输入顺序。"""

    if workers < 1 or queue_size < 0:
        raise ValueError("workers must be positive and queue_size non-negative")
    values = list(items)
    queue: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(maxsize=queue_size)
    results: list[str | None] = [None] * len(values)

    async def consumer() -> None:
        while True:
            job = await queue.get()
            try:
                if job is None:
                    return
                index, value = job
                results[index] = await handler(value)
            finally:
                queue.task_done()

    tasks = [asyncio.create_task(consumer()) for _ in range(workers)]
    try:
        for job in enumerate(values):
            await queue.put(job)
        for _ in tasks:
            await queue.put(None)
        await queue.join()
        await asyncio.gather(*tasks)
        return [value for value in results if value is not None]
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


if __name__ == "__main__":
    async def demo() -> None:
        async def upper(value: str) -> str:
            await asyncio.sleep(0)
            return value.upper()

        assert await collect(["a", "b"]) == ["a", "b"]
        assert await collect_batches(["a", "b", "c"], 2) == [["a", "b"], ["c"]]
        assert await process_queue(["a", "b"], upper, workers=2) == ["A", "B"]

    asyncio.run(demo())
