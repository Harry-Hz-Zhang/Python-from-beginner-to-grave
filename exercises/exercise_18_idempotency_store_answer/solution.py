"""题目 18 参考答案：集合幂等与线程安全结果缓存。"""

from collections.abc import Callable
from threading import Event, Lock


def run_once(
    key: str, seen: set[str], action: Callable[[], str]
) -> tuple[str | None, bool]:
    """首次执行 action，后续调用直接返回未执行标记。"""

    if not key:
        raise ValueError("key cannot be empty")
    if key in seen:
        return None, False
    seen.add(key)
    return action(), True


def run_once_many(
    keys: list[str], seen: set[str], action: Callable[[str], str]
) -> list[str]:
    """批量执行尚未出现过的 key，跳过重复项。"""

    values: list[str] = []
    for key in keys:
        result, executed = run_once(key, seen, lambda key=key: action(key))
        if executed and result is not None:
            values.append(result)
    return values


class IdempotencyStore:
    """为同步 action 保存成功结果和最小统计。"""

    def __init__(self) -> None:
        self._lock = Lock()
        self._results: dict[str, str] = {}
        self._inflight: dict[str, Event] = {}
        self._calls = self._hits = self._failures = 0

    def execute(self, key: str, action: Callable[[], str]) -> tuple[str | None, bool]:
        if not key.strip():
            raise ValueError("key cannot be empty")
        while True:
            with self._lock:
                self._calls += 1
                if key in self._results:
                    self._hits += 1
                    return self._results[key], False
                waiter = self._inflight.get(key)
                if waiter is None:
                    self._inflight[key] = Event()
                    break
            waiter.wait()
        try:
            value = action()
        except Exception:
            with self._lock:
                self._failures += 1
                waiter = self._inflight.pop(key)
                waiter.set()
            raise
        with self._lock:
            self._results[key] = value
            waiter = self._inflight.pop(key)
            waiter.set()
        return value, True

    def clear(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._results.clear()
            else:
                self._results.pop(key, None)

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {"calls": self._calls, "hits": self._hits, "failures": self._failures}


if __name__ == "__main__":
    seen: set[str] = set()
    assert run_once_many(["a", "a", "b"], seen, str.upper) == ["A", "B"]
    cache = IdempotencyStore()
    assert cache.execute("x", lambda: "ok") == ("ok", True)
    assert cache.execute("x", lambda: "bad") == ("ok", False)
