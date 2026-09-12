"""题目 32 参考答案：标准库 LRU 缓存。"""

from collections.abc import Callable
from functools import lru_cache, wraps
from time import monotonic


@lru_cache(maxsize=2)
def square(number: int) -> int:
    return number * number


@lru_cache(maxsize=2)
def cube(number: int) -> int:
    """第二个独立缓存函数，用于比较各自的缓存空间。"""

    return number * number * number


def cached_pair(number: int) -> tuple[int, int]:
    """组合两个缓存函数的结果，演示缓存函数可以像普通函数一样复用。"""

    return square(number), cube(number)


def ttl_cache[T, R](maxsize: int, ttl: float, clock: Callable[[], float] = monotonic):
    """教学版 TTL 缓存：基于字典，过期即重新计算。"""

    if maxsize < 1 or ttl <= 0:
        raise ValueError("invalid cache configuration")
    def decorate(function: Callable[..., R]) -> Callable[..., R]:
        cache: dict[tuple[object, ...], tuple[float, R]] = {}

        @wraps(function)
        def wrapped(*args: object, **kwargs: object) -> R:
            key = args + tuple(sorted(kwargs.items()))
            now = clock()
            hit = cache.get(key)
            if hit and now - hit[0] < ttl:
                return hit[1]
            value = function(*args, **kwargs)
            cache[key] = (now, value)
            while len(cache) > maxsize:
                del cache[next(iter(cache))]
            return value

        wrapped.cache_clear = cache.clear  # type: ignore[attr-defined]
        return wrapped
    return decorate


def cached_square(number: int) -> int:
    """组合缓存 API 的示例入口。"""

    return square(number)


if __name__ == "__main__":
    square.cache_clear()
    assert square(3) == 9 and square(3) == 9
    assert square.cache_info().hits == 1
    assert cube(2) == 8
    assert cached_pair(2) == (4, 8)
    square(4)
    square(5)
    square(3)
    assert square.cache_info().currsize <= 2
