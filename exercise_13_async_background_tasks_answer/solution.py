"""题目 13 参考答案：后台任务注册表与可取消生命周期。"""

import asyncio
from collections.abc import Awaitable


async def run_in_background(work: Awaitable[str]) -> str:
    """把 awaitable 放入任务并返回最终结果。"""

    task = asyncio.create_task(work)
    return await task


async def run_many(works: list[Awaitable[str]]) -> list[str]:
    """启动多个后台协程并按输入顺序收集结果。"""

    tasks = [asyncio.create_task(work) for work in works]
    try:
        return list(await asyncio.gather(*tasks))
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


class BackgroundRegistry:
    """按名称跟踪活动任务，完成后自动移除。"""

    def __init__(self) -> None:
        self._active: dict[str, asyncio.Task[str]] = {}
        self._results: dict[str, str] = {}

    def start(self, name: str, work: Awaitable[str]) -> asyncio.Task[str]:
        if not name.strip() or name in self._active:
            raise ValueError("task name must be unique and non-blank")
        task = asyncio.create_task(work)
        self._active[name] = task

        def done(done_task: asyncio.Task[str]) -> None:
            self._active.pop(name, None)
            if not done_task.cancelled() and done_task.exception() is None:
                self._results[name] = done_task.result()

        task.add_done_callback(done)
        return task

    def result(self, name: str) -> str:
        """读取已完成任务结果，未知名称抛 KeyError。"""

        return self._results[name]

    async def cancel_all(self) -> None:
        """取消并回收所有活动任务。"""

        tasks = list(self._active.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def _demo() -> None:
    async def work(value: str) -> str:
        await asyncio.sleep(0)
        return value.upper()

    assert await run_in_background(work("a")) == "A"
    assert await run_many([work("b"), work("c")]) == ["B", "C"]


if __name__ == "__main__":
    asyncio.run(_demo())
