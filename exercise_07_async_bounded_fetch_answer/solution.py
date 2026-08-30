"""题目 07 参考答案：gather、信号量、超时与取消清理。"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable


async def _fetch_one(
    fetch: Callable[[str], Awaitable[str]], item: str, semaphore: asyncio.Semaphore | None, timeout: float | None
) -> str:
    async def call() -> str:
        if semaphore is None:
            return await fetch(item)
        async with semaphore:
            return await fetch(item)

    return await asyncio.wait_for(call(), timeout) if timeout is not None else await call()


async def fetch_all(
    fetch: Callable[[str], Awaitable[str]],
    ids: Iterable[str],
    *,
    max_concurrency: int | None = None,
    timeout: float | None = None,
) -> list[str]:
    """并发等待所有 id，结果按输入顺序；可选限制并发与超时。"""

    values = list(ids)
    if max_concurrency is not None and max_concurrency < 1:
        raise ValueError("max_concurrency must be positive")
    if timeout is not None and timeout <= 0:
        raise ValueError("timeout must be positive")
    semaphore = asyncio.Semaphore(max_concurrency) if max_concurrency is not None else None
    tasks = [asyncio.create_task(_fetch_one(fetch, item, semaphore, timeout)) for item in values]
    if not tasks:
        return []
    try:
        return list(await asyncio.gather(*tasks))
    except BaseException:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


async def fetch_dict(
    fetch: Callable[[str], Awaitable[str]],
    ids: Iterable[str],
    *,
    max_concurrency: int | None = None,
    timeout: float | None = None,
) -> dict[str, str]:
    """将批量结果重新配成字典，重复 id 由后一个结果覆盖。"""

    keys = list(ids)
    values = await fetch_all(fetch, keys, max_concurrency=max_concurrency, timeout=timeout)
    return dict(zip(keys, values, strict=True))


if __name__ == "__main__":
    async def fake(item: str) -> str:
        await asyncio.sleep(0)
        return item.upper()

    async def demo() -> None:
        assert await fetch_all(fake, ["a", "b"], max_concurrency=1) == ["A", "B"]
        assert await fetch_dict(fake, ["a", "a"]) == {"a": "A"}
        assert await fetch_all(fake, []) == []

    asyncio.run(demo())
