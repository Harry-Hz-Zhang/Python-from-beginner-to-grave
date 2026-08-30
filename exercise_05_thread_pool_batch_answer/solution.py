"""题目 05 参考答案：线程池顺序映射与按项重试。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor


def parallel_apply[T, R](items: Iterable[T], worker: Callable[[T], R], workers: int = 2) -> list[R]:
    """在线程池执行 worker，``map`` 保证结果顺序。"""

    if workers < 1:
        raise ValueError("workers must be positive")
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(worker, items))


def _double(number: int) -> int:
    return number * 2


def parallel_double(numbers: Iterable[int], workers: int = 2) -> list[int]:
    """在线程池中把每个数字乘二。"""

    return parallel_apply(numbers, _double, workers)


def _retry_one[T, R](item: T, worker: Callable[[T], R], retries: int) -> R:
    """只重试当前项，避免失败任务影响其他 Future。"""

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return worker(item)
        except Exception as error:  # noqa: BLE001 - 保留最后一个业务异常
            last_error = error
            if attempt == retries:
                raise
    assert last_error is not None
    raise last_error


def parallel_apply_retry[T, R](
    items: Iterable[T], worker: Callable[[T], R], workers: int = 2, retries: int = 1
) -> list[R]:
    """并行执行并按项重试；最终异常向外传播。"""

    if retries < 0:
        raise ValueError("retries must be non-negative")
    if workers < 1:
        raise ValueError("workers must be positive")
    values = list(items)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        jobs = [executor.submit(_retry_one, item, worker, retries) for item in values]
        return [job.result() for job in jobs]


def parallel_sum(numbers: Iterable[int], workers: int = 2) -> int:
    """复用并行入口求和，空输入返回 0。"""

    return sum(parallel_double(numbers, workers)) // 2


if __name__ == "__main__":
    assert parallel_double([1, -2, 3]) == [2, -4, 6]
    assert parallel_apply(["a", "bb"], len, workers=1) == [1, 2]
    assert parallel_sum([1, 2, 3]) == 6
    calls: dict[int, int] = {}

    def flaky(value: int) -> int:
        calls[value] = calls.get(value, 0) + 1
        if calls[value] == 1:
            raise RuntimeError("temporary")
        return value

    assert parallel_apply_retry([1, 2], flaky, retries=1) == [1, 2]
