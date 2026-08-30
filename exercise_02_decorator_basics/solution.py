from __future__ import annotations
from functools import wraps
from typing import Callable, TypeVar, cast, Any


def count_calls[R](func: Callable[..., R]) -> Callable[..., R]:
    @wraps(func)
    def wrapper(*args, **kwargs) -> R:
        wrapper.calls += 1
        return func(*args, **kwargs)

    wrapper.calls = 0
    return wrapper

class count_calls_:
    def __init__(self, msg) -> None:
        self.msg = msg

    # # 1. 泛型 [R] 加在 __call__ 方法上，准确捕获被修饰函数的返回值
    def __call__[R](self, func: Callable[..., R]) -> Callable[..., R]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> R:
            wrapper.calls += 1
            if self.msg:
                print(f"[{self.msg}] 函数 {func.__name__} 被调用第 {wrapper.calls} 次")
            return func(*args, **kwargs)

        # 2. 属性必须挂载到 wrapper 函数本身
        wrapper.calls = 0
        return wrapper

    # def __call__(self, *args: Any, **kwargs: Any) -> None:
    #     func = args[0]
    #     def outer(*w_args, **w_kwargs):
    #         ...


def reset(func: Callable[..., Any]) -> None:
    if not hasattr(func, 'calls'):
        raise TypeError('reset() must be called before calling reset()')
    func.calls = 0

@count_calls_("")
def add(x: int, y: int) -> None | int:
    return x + y

if __name__ == '__main__':
    assert add(1, 2) == 3
    assert add.__name__ == 'add'

    print(add.calls)
    reset(add)
    print(add.calls)