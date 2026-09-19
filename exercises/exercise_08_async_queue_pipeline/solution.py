from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable


async def collect(items: Iterable[str]) -> list[str]:
    """使用 asyncio.Queue 完成经典单生产者-单消费者的消息传递流水线。
    
    【核心设计考量与知识点】：
    1. 异步队列（asyncio.Queue）：
       是 Python 异步编程中最核心的解耦组件，天然支持基于协程的消息等待与唤醒。
    2. 队列终止哨兵（Sentinel / Poison Pill）：
       在生产完所有消息后，向队列末尾放入一个特殊标记对象 `None`（毒丸）。
       消费者在循环中 `while (item := await queue.get()) is not None:` 持续读取，
       一旦读取到 None 即获知生产端已无后续消息，从而安全退出消费循环，避免永久挂起。
    3. 队列任务生命周期管理：
       - 每次处理完毕一条有效消息，必须显式调用 `queue.task_done()` 扣减未完成计数；
       - 消费到哨兵 None 也需要 `queue.task_done()`；
       - 最后使用 `await queue.join()` 阻塞等待，直到内部未完成计数归零，确保所有入队任务已被彻底消化。
    """
    queue: asyncio.Queue[str | None] = asyncio.Queue()

    # 1. 生产者逻辑：将所有元素入队，并以 None 作为终止哨兵
    for item in items:
        await queue.put(item)
    await queue.put(None)

    result: list[str] = []

    # 2. 消费者逻辑：持续消费直到遇到 None
    while (item := await queue.get()) is not None:
        result.append(item)
        queue.task_done()
    # 哨兵本身的消费也必须标记 task_done
    queue.task_done()

    # 3. 等待队列完全清空
    await queue.join()
    return result


async def collect_batches(items: Iterable[str], batch_size: int = 2) -> list[list[str]]:
    """将消息序列按固定 batch_size 大小分批聚合。
    
    【切片批处理与边界防护】：
    1. 参数校验：batch_size 必须 >= 1，否则抛出 ValueError；
    2. 使用步长切片 `values[index : index + batch_size]` 进行定长分块；
    3. 最后剩余不足 batch_size 大小的分片保持其实际长度（不进行填充）。
    """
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
    """进阶工业级流水线：带背压（Backpressure）的多 Worker 消费池，且恢复输入顺序。
    
    【架构精要——多消费者、背压与顺序保真】：
    1. 有界队列与背压（Backpressure，queue_size > 0）：
       当生产者速度远快于异步消费处理时，无界队列会导致内存无限暴涨（OOM）。
       通过设定 `maxsize=queue_size`，当队列堆积满时，生产者调用 `await queue.put()` 会被自动挂起，
       形成物理层面的背压反制，自适应匹配下游消费吞吐。
    2. 多消费者哨兵停机：
       若启动了 N 个 worker 协程，则生产端必须在末尾投递 N 个 `None`，保证每个消费者都能消费到一个毒丸并正常终止。
    3. 结果乱序消除（In-order Restoration）：
       在并发多 worker 消费场景下，不同数据项耗时不同，消费完成的自然先后顺序是打乱的。
       解决方案：生产者入队时携带元组 `(index, value)`，消费者拿到处理结果后写入预分配列表的指定索引位置
       `results[index] = await handler(value)`，实现零排序开销的原生顺序还原。
    4. 异常安全保障（try ... except BaseException）：
       单个任务出现致命异常时，取消所有正在执行的消费者 worker 并等待其安全退出，杜绝协程孤儿化。
    """
    if workers < 1 or queue_size < 0:
        raise ValueError("workers must be positive and queue_size non-negative")

    values = list(items)
    # 队列中存储 (原始索引, 字符串值) 或 结束哨兵 None
    queue: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(maxsize=queue_size)
    # 预分配槽位以还原输入顺序
    results: list[str | None] = [None] * len(values)

    async def consumer() -> None:
        """后台独立工作协程。"""
        while True:
            job = await queue.get()
            try:
                if job is None:
                    return
                index, value = job
                results[index] = await handler(value)
            finally:
                queue.task_done()

    async def producer() -> None:
        """后台生产协程：负责将数据项及停机毒丸入队，并等待全部完成。"""
        for job in enumerate(values):
            await queue.put(job)
        for _ in range(workers):
            await queue.put(None)
        await queue.join()

    # 协同式任务组调度：将生产者与所有消费者交由单一 gather 并发联合管控
    producer_task = asyncio.create_task(producer())
    tasks = [asyncio.create_task(consumer()) for _ in range(workers)]
    all_tasks = [producer_task, *tasks]

    try:
        # 一旦任意 worker 抛出异常，gather 立即察觉并向上抛出，绝不会陷入 queue.join 死锁
        await asyncio.gather(*all_tasks)
        return [val for val in results if val is not None]
    except BaseException:
        # 异常熔断与级联取消所有关联协程
        for task in all_tasks:
            task.cancel()
        await asyncio.gather(*all_tasks, return_exceptions=True)
        raise



if __name__ == "__main__":
    # 模块自测断言（覆盖队列顺序、分批、背压 worker 池、异常取消等场景）
    async def echo_upper(text: str) -> str:
        await asyncio.sleep(0.01)
        return text.upper()

    async def run_suite() -> None:
        # 1. 基础单队列收发
        assert await collect(["x", "y", "z"]) == ["x", "y", "z"]
        assert await collect([]) == []

        # 2. 分批校验
        assert await collect_batches(["a", "b", "c", "d", "e"], 2) == [["a", "b"], ["c", "d"], ["e"]]
        assert await collect_batches([], 3) == []

        # 3. 分批非法参数
        try:
            await collect_batches(["a"], 0)
            raise AssertionError("Should raise ValueError for batch_size < 1")
        except ValueError:
            pass

        # 4. 多消费者并发处理与顺序保真
        raw_items = [f"item_{i}" for i in range(10)]
        processed = await process_queue(raw_items, echo_upper, workers=3, queue_size=2)
        assert processed == [f"ITEM_{i}" for i in range(10)], "顺序必须与输入严格一致"

        # 5. 空输入测试
        assert await process_queue([], echo_upper, workers=2) == []

        # 6. 非法 worker 参数校验
        try:
            await process_queue(["a"], echo_upper, workers=0)
            raise AssertionError("Should raise ValueError for workers < 1")
        except ValueError:
            pass

        # 7. 异常向外传播测试
        async def fail_handler(text: str) -> str:
            if text == "bad":
                raise RuntimeError("poisoned item")
            return text

        try:
            await process_queue(["ok", "bad", "ok"], fail_handler, workers=2)
            raise AssertionError("Should raise RuntimeError")
        except RuntimeError as err:
            assert "poisoned item" in str(err)

        print("Exercise 08 verified successfully!")

    asyncio.run(run_suite())