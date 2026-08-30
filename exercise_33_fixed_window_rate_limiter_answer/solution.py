"""题目 33 参考答案：固定窗口与可注入时钟。"""

from collections.abc import Callable


class RateLimiter:
    def __init__(self, limit: int) -> None:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        self.limit = limit
        self._counts: dict[str, int] = {}

    def allow(self, user_id: str) -> bool:
        count = self._counts.get(user_id, 0)
        if count >= self.limit:
            return False
        self._counts[user_id] = count + 1
        return True

    def reset(self, user_id: str) -> None:
        self._counts.pop(user_id, None)

    def remaining(self, user_id: str) -> int:
        """返回当前窗口还可调用的次数。"""

        return max(0, self.limit - self._counts.get(user_id, 0))


class WindowRateLimiter:
    """按用户和时间窗口计数，边界时刻开启新窗口。"""

    def __init__(self, limit: int, window: float, clock: Callable[[], float]):
        if limit < 0 or window <= 0:
            raise ValueError("invalid limit or window")
        self.limit, self.window, self.clock = limit, window, clock
        self._state: dict[str, tuple[float, int]] = {}

    def _current(self, user_id: str) -> tuple[float, int]:
        start, count = self._state.get(user_id, (self.clock(), 0))
        now = self.clock()
        if now >= start + self.window:
            start, count = now, 0
        self._state[user_id] = (start, count)
        return start, count

    def allow(self, user_id: str) -> bool:
        start, count = self._current(user_id)
        if count >= self.limit:
            return False
        self._state[user_id] = (start, count + 1)
        return True

    def retry_after(self, user_id: str) -> float:
        start, count = self._current(user_id)
        return 0.0 if count < self.limit else max(0.0, start + self.window - self.clock())


if __name__ == "__main__":
    limiter = RateLimiter(2)
    assert limiter.remaining("u") == 2
    assert limiter.allow("u") and limiter.remaining("u") == 1
    limiter.reset("u")
    assert limiter.remaining("u") == 2
    assert limiter.allow("other")
    assert limiter.remaining("missing") == 2
    try:
        RateLimiter(-1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative limit should fail")
