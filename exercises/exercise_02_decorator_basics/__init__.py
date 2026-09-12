"""题目 02：第一次认识装饰器。

广告 Agent 常常要给函数增加日志、计数或权限检查。本题只做一个最小的同步装饰器，
不处理异步、不处理重试、不引入第三方库。请在 ``solution.py`` 中完成后再自己写测试。

【必须定义】
1. ``count_calls(function)``：返回一个新函数。新函数每调用一次，就把自己的 ``call_count``
   加 1，然后把参数原样传给 ``function`` 并返回结果。
2. ``reset_calls(function) -> None``：把由 ``count_calls`` 产生的 ``call_count`` 重置为 0；
   传入没有该属性的函数时抛 ``TypeError``。
3. 两个函数都要保留原函数的名字和文档字符串；可以使用标准库 ``functools.wraps``。

示例：
```python
@count_calls
def add(a, b):
    return a + b
```

【必须掌握】函数也是对象；``def wrapper(*args, **kwargs)``；闭包；``return wrapper``；
装饰器语法 ``@count_calls``；``functools.wraps``；给函数对象增加属性；Python 3.12+ 的函数类型参数语法 ``def count_calls[R](...)``。

【验收】普通函数调用一次和多次；参数与返回值保持不变；``call_count`` 正确；异常仍然
向外抛出；重置后从 0 重新计数；原函数的 ``__name__`` 和 ``__doc__`` 保留。至少 8 个断言。
"""

__all__: list[str] = []
