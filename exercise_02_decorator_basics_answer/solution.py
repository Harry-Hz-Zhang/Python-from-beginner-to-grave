"""题目 02 参考答案：带计数和重置功能的同步装饰器。"""

from collections.abc import Callable
from functools import wraps
from typing import Any, cast


def count_calls[R](function: Callable[..., R]) -> Callable[..., R]:
    """返回一个保留元数据、并记录调用次数的包装函数。"""

    @wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> R:
        wrapper.call_count += 1
        return function(*args, **kwargs)

    wrapper.call_count = 0
    return cast(Callable[..., R], wrapper)


def reset_calls(function: Callable[..., Any]) -> None:
    """重置 count_calls 产生的计数。"""

    if not hasattr(function, "call_count"):
        raise TypeError("function was not decorated by count_calls")
    function.call_count = 0


if __name__ == "__main__":
    @count_calls
    def add(a: int, b: int) -> int:
        """返回两个整数的和。"""

        return a + b

    assert add.__name__ == "add"
    assert add.__doc__ == "返回两个整数的和。"
    assert add(1, 2) == 3
    assert add.call_count == 1
    assert add(2, 3) == 5
    assert add.call_count == 2
    reset_calls(add)
    assert add.call_count == 0
    try:
        reset_calls(lambda: None)
    except TypeError:
        pass
    else:
        raise AssertionError("plain function should be rejected")
