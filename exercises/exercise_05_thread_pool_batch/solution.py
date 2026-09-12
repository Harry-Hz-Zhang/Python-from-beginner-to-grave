# import time
# from concurrent.futures import ThreadPoolExecutor
# from multiprocessing import RLock
#
#
# def worker(n, lock):
#     with lock:
#         print(f"worker{n} started")
#     time.sleep(1)
#     return f"worker{n} done"
#
# if __name__ == '__main__':
#     lock = RLock()
#     with ThreadPoolExecutor(max_workers=10) as executor:
#         futures = [executor.submit(worker, n, lock) for n in range(10)]
#
#         executor.shutdown(wait=True)
#
#         for f in futures:
#             print(f.result())
#
#         print(f"all done")
import sys
from collections.abc import Iterable, Callable
from concurrent.futures import ThreadPoolExecutor

from textual import worker


def parallel_apply[T, R](work: Callable[[T], R], items: Iterable[T], num: int = 2) -> Iterable[R]:
    if num < 1:
        raise ValueError("num should be a positive integer")
    with ThreadPoolExecutor(max_workers=num) as executor:
        return list(executor.map(work, items))


def _double(x: int) -> int:
    return x * 2


def parallel_double(numbers: Iterable[int]) -> Iterable[int]:
    return parallel_apply(_double, numbers)


def _retry_one[T, R](item: T, worker: Callable[[T], R], retries: int = 3) -> T:
    last_error = None

    for i in range(retries):
        try:
            return worker(item)
        except Exception as exc:
            last_error = exc
            if i == retries - 1:
                raise
    assert last_error is not None
    raise last_error

from itertools import repeat

def parallel_apply_retry[T, R](items: Iterable[T], num: int = 2, retries: int = 3) -> Iterable[R]:
    if num < 1:
        raise ValueError("num should be a positive integer")
    if retries <= 0:
        raise ValueError("num should be a positive integer")

    v = list(range(num))


    with ThreadPoolExecutor(max_workers=num) as executor:
        fu = [executor.map(
            _retry_one,
            items,  # 第1个参数: 依次是 "task1", "task2", "task3"
            repeat(worker),  # 第2个参数: 依次是 worker, worker, worker
            repeat(retries),  # 第3个参数: 依次是 3, 3, 3
        )]
        return fu

    # with ThreadPoolExecutor() as executor:
    #     results = executor.map(lambda item: _retry_one(item, worker, retries), items)
    #     return list(results)

def parallel_sum(numbers: Iterable[int], workers: int = 2) -> int:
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