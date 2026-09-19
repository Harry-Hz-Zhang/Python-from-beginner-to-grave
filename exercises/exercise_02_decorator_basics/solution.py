from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any


def count_calls[R](function: Callable[..., R]) -> Callable[..., R]:
    """函数调用计数装饰器。
    
    【核心设计与知识点解析】：
    1. Python 3.12+ 泛型语法 [R]：
       使用 PEP 695 的类型参数语法直接声明返回类型泛型 R。这保证了被装饰函数无论返回什么类型
       （int, str, dict 等），IDE 和类型检查工具（mypy/pyright）都能精确推断返回值类型，不丢失类型提示。
    2. 函数作为一等公民（First-Class Citizens）：
       在 Python 中函数是普通对象，可以被赋值、传参、并在其上动态挂载属性。
       我们在内部闭包 wrapper 上绑定 call_count 属性，实现无侵入的状态统计。
    3. @wraps(function) 的机制：
       若不使用 wraps，被装饰后函数的 __name__ 会变成 'wrapper'，__doc__ 也会丢失。
       functools.wraps 会将被装饰函数的 __name__、__doc__、__annotations__ 等元数据复制到 wrapper 上。
    """

    @wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> R:
        """闭包包装器：拦截对目标函数的每一次调用。"""
        # 每次被调用时，计数器递增 1
        wrapper.call_count += 1
        # 原样解包透传位置参数和关键字参数，并返回目标函数的执行结果
        return function(*args, **kwargs)

    # 在函数创建之初初始化计数属性为 0
    wrapper.call_count = 0
    return wrapper


def reset_calls(function: Callable[..., Any]) -> None:
    """重置被 count_calls 装饰函数的调用计数器。
    
    【设计考量】：
    必须严格防御非法传参。如果传入的对象没有 call_count 属性（说明它不是由 count_calls 装饰的有效函数），
    按照契约立即抛出 TypeError，避免让调用方误以为重置成功。
    """
    if not hasattr(function, "call_count"):
        raise TypeError(f"Object {function!r} does not have a 'call_count' attribute")
    function.call_count = 0


if __name__ == "__main__":
    # 模块自测断言（契约与边界测试验证）

    # 1. 基础调用与元数据保留
    @count_calls
    def add(a: int, b: int) -> int:
        """计算两个整数之和。"""
        return a + b

    assert add.__name__ == "add", "函数名必须被保留"
    assert add.__doc__ == "计算两个整数之和。", "文档字符串必须被保留"
    assert add.call_count == 0, "初始计数必须为 0"

    # 2. 多次调用与参数透传
    assert add(1, 2) == 3
    assert add(10, 20) == 30
    assert add.call_count == 2, "调用 2 次后计数应为 2"

    # 3. 关键字参数支持
    assert add(a=5, b=6) == 11
    assert add.call_count == 3

    # 4. 计数重置机制
    reset_calls(add)
    assert add.call_count == 0, "重置后计数归零"
    assert add(2, 3) == 5
    assert add.call_count == 1, "重置后再次调用从 1 重新计数"

    # 5. 异常向外传播时不吞噬异常
    @count_calls
    def boom() -> None:
        raise ValueError("something went wrong")

    try:
        boom()
        raise AssertionError("Should have raised ValueError")
    except ValueError:
        pass
    assert boom.call_count == 1, "即使内部抛出异常，调用次数也已记录"

    # 6. 非法调用 reset_calls 防御
    def normal_func() -> None:
        pass

    try:
        reset_calls(normal_func)
        raise AssertionError("Should raise TypeError on unadorned function")
    except TypeError:
        pass

    print("Exercise 02 verified successfully!")