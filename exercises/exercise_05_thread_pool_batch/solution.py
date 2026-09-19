from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor


def parallel_apply[T, R](items: Iterable[T], worker: Callable[[T], R], workers: int = 2) -> list[R]:
    """使用多线程池并发处理任务序列，并严格保持输入项的原始顺序。
    
    【核心知识点解析】：
    1. ThreadPoolExecutor 架构：
       适合用于 I/O 密集型任务（如并发网络请求、本地大文件并发读取、下游外部 API 批量调用）。
       虽然 Python 存在 GIL（全局解释器锁），但在进行系统 I/O 调用时 GIL 会主动释放，实现真正的多核并发加速。
    2. executor.map 的行为：
       - 自动根据 workers 大小调度工作线程；
       - 与 Python 内置的 map 类似，它会严格按照传入 items 的顺序产出结果，无需手动记录索引排序；
       - 若 worker 内部抛出异常，在遍历或消费该结果项时会自动向外重新抛出。
    3. 参数安全校验：
       workers 必须 >= 1，非法入参直接抛出 ValueError。
    """
    if workers < 1:
        raise ValueError("workers must be positive")
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(worker, items))


def _double(number: int) -> int:
    """内部辅助算子：计算单数字翻倍。"""
    return number * 2


def parallel_double(numbers: Iterable[int], workers: int = 2) -> list[int]:
    """在线程池中并行计算整数倍增。
    
    通过复用底层的通用并行算子 parallel_apply，实现单一职责与代码复用。
    """
    return parallel_apply(numbers, _double, workers)


def _retry_one[T, R](item: T, worker: Callable[[T], R], retries: int) -> R:
    """针对单个任务项的私有重试包装器。
    
    【弹性工程设计】：
    在分布式或并发批量任务中，“部分失败（Partial Failure）”是常态。
    - 将重试范围精确收敛在单个任务内部，避免单个数据项的网络抖动导致整个批次被迫推倒重来；
    - 最大尝试次数为 retries + 1（初始 1 次 + 重试 retries 次）；
    - 若耗尽重试次数仍失败，保留并抛出最后一个真实的业务异常。
    """
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return worker(item)
        except Exception as error:  # noqa: BLE001 - 捕获广义业务异常以供重试决策
            last_error = error
            if attempt == retries:
                raise
    assert last_error is not None
    raise last_error


def parallel_apply_retry[T, R](
    items: Iterable[T], worker: Callable[[T], R], workers: int = 2, retries: int = 1
) -> list[R]:
    """并发执行批量任务，并为每个独立任务项提供独立的重试保障。
    
    【执行流程与 Future 收集】：
    1. 转换为列表 values = list(items)：避免惰性可迭代对象在多线程迭代时产生竞态；
    2. 使用 executor.submit(_retry_one, ...) 为每一项提交独立的 Future；
    3. 按照提交顺序通过 job.result() 阻塞等待并取回结果，保证返回值顺序与输入完全一一对应；
    4. 离开 with 上下文管理器时，线程池会自动执行 shutdown(wait=True)，确保所有后台工作线程被正确回收。
    """
    if retries < 0:
        raise ValueError("retries must be non-negative")
    if workers < 1:
        raise ValueError("workers must be positive")

    values = list(items)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        jobs = [executor.submit(_retry_one, item, worker, retries) for item in values]
        return [job.result() for job in jobs]


def parallel_sum(numbers: Iterable[int], workers: int = 2) -> int:
    """并行求和算子：复用并行翻倍后求和折半，空输入安全返回 0。"""
    return sum(parallel_double(numbers, workers)) // 2


if __name__ == "__main__":
    # 模块自测断言（覆盖题面 12 个核心契约场景）

    # 1. 基础翻倍与顺序保持
    assert parallel_double([1, -2, 3]) == [2, -4, 6]
    assert parallel_double([]) == []

    # 2. 通用 worker 变换
    assert parallel_apply(["hello", "world", "!"], len, workers=2) == [5, 5, 1]

    # 3. 并行求和
    assert parallel_sum([1, 2, 3, 4]) == 10
    assert parallel_sum([]) == 0

    # 4. 非法参数校验
    try:
        parallel_double([1, 2], workers=0)
        raise AssertionError("Should raise ValueError for workers < 1")
    except ValueError:
        pass

    try:
        parallel_apply_retry([1], lambda x: x, retries=-1)
        raise AssertionError("Should raise ValueError for negative retries")
    except ValueError:
        pass

    # 5. 单项重试机制验证
    flaky_counts: dict[int, int] = {}

    def flaky_task(val: int) -> int:
        flaky_counts[val] = flaky_counts.get(val, 0) + 1
        # 仅在第一次执行时失败，第二次重试成功
        if flaky_counts[val] == 1:
            raise RuntimeError("flaky network glitch")
        return val * 10

    # 允许 1 次重试，应该全部成功
    result = parallel_apply_retry([1, 2], flaky_task, workers=2, retries=1)
    assert result == [10, 20]
    assert flaky_counts[1] == 2, "第 1 项应重试了一次"
    assert flaky_counts[2] == 2, "第 2 项应重试了一次"

    # 6. 重试耗尽后的异常传播
    def always_fail(val: int) -> int:
        raise ValueError("fatal error")

    try:
        parallel_apply_retry([1], always_fail, retries=2)
        raise AssertionError("Should propagate exception after retries exhausted")
    except ValueError as err:
        assert "fatal error" in str(err)

    print("Exercise 05 verified successfully!")