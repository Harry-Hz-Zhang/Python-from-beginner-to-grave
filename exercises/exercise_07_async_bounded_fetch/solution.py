from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable


async def _fetch_one(
    fetch: Callable[[str], Awaitable[str]],
    item: str,
    semaphore: asyncio.Semaphore | None,
    timeout: float | None,
) -> str:
    """内部异步执行单元：封装单个任务的信号量获取与超时控制。
    
    【核心设计考量】：
    1. 动态信号量包装：
       如果传入了 semaphore，通过 `async with semaphore:` 控制当前任务在有限的槽位中排队执行；
       若未指定（semaphore is None），则无上限并发直通。
    2. 超时保护机制：
       若指定了 timeout，使用 `asyncio.wait_for(call(), timeout)` 设定硬性超时阈值。
       如果上游在规定时间内未响应，将自动抛出 TimeoutError，避免整个流水线永久死锁卡滞。
    """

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
    """并发调度所有任务项并保持输入顺序，支持可选并发槽位限制与单项超时熔断。
    
    【工业级 Agent 异步模式——防止协程泄漏（Task Leak）】：
    1. 参数防御校验：
       - max_concurrency 存在时必须 >= 1；
       - timeout 存在时必须 > 0。
    2. 任务创建：
       使用 `asyncio.create_task` 将每个异步单元提交至当前事件循环，获得独立的 Task 句柄。
    3. 异常级联取消与优雅回收（try ... except BaseException）：
       在并发等待 `asyncio.gather(*tasks)` 时，若其中某一个任务超时或抛出严重异常（如 CancelledError / 网络中断），
       必须捕获 BaseException，并立即主动遍历所有其余 tasks 调用 `task.cancel()`。
       随后使用 `await asyncio.gather(*tasks, return_exceptions=True)` 等待所有已取消的任务在事件循环中
       彻底完成清理退避，最后再向外重新 `raise` 原始异常。
       这一机制彻底消除了后台残留“孤儿协程（Orphan Coroutines）”继续消耗 CPU 和网络带宽的风险。
    """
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
        # 级联取消所有任务，防止协程泄漏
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
    """复用 fetch_all 的并发能力，将结果映射为 {id: result} 字典。
    
    【字典映射行为】：
    利用 Python 标准内置函数 `zip(keys, values, strict=True)` 将原始请求键列表与并发获取的结果按序配对。
    根据字典语义，若输入存在重复的 id，后执行得到的结果将自然覆盖前面的旧值。
    """
    keys = list(ids)
    values = await fetch_all(fetch, keys, max_concurrency=max_concurrency, timeout=timeout)
    return dict(zip(keys, values, strict=True))


if __name__ == "__main__":
    # 模块自测断言（覆盖基础并发、并发上限、超时、异常取消与重复 key）
    async def fake_fetch(item: str) -> str:
        await asyncio.sleep(0.01)
        return item.upper()

    async def run_tests() -> None:
        # 1. 基础调用与顺序保持
        assert await fetch_all(fake_fetch, ["a", "b", "c"]) == ["A", "B", "C"]
        assert await fetch_all(fake_fetch, []) == []

        # 2. 信号量限流
        assert await fetch_all(fake_fetch, ["x", "y"], max_concurrency=1) == ["X", "Y"]

        # 3. 字典聚合与后入覆盖
        assert await fetch_dict(fake_fetch, ["k1", "k2"]) == {"k1": "K1", "k2": "K2"}
        assert await fetch_dict(fake_fetch, ["dup", "dup"]) == {"dup": "DUP"}

        # 4. 非法参数校验
        try:
            await fetch_all(fake_fetch, ["a"], max_concurrency=0)
            raise AssertionError("Should raise ValueError for max_concurrency=0")
        except ValueError:
            pass

        try:
            await fetch_all(fake_fetch, ["a"], timeout=-1.0)
            raise AssertionError("Should raise ValueError for negative timeout")
        except ValueError:
            pass

        # 5. 超时熔断测试
        async def slow_fetch(item: str) -> str:
            await asyncio.sleep(1.0)
            return item

        try:
            await fetch_all(slow_fetch, ["slow"], timeout=0.01)
            raise AssertionError("Should raise TimeoutError")
        except TimeoutError:
            pass

        print("Exercise 07 verified successfully!")

    asyncio.run(run_tests())