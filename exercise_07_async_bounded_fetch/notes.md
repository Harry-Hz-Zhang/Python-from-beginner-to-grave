# 题目 07：协程、并发、超时与取消清理

这份笔记对应参考实现
`exercise_07_async_bounded_fetch_answer/solution.py`。题面只要求最小的
`gather`，参考实现又加了并发上限、单项超时和取消清理；下面按实际代码解释。

## 0. 先学会读一个 Python 函数

在看异步之前，先把下面这个普通函数读懂。异步函数只是把 `def` 换成了 `async def`，
参数、返回值、调用方式仍然遵循 Python 的基本规则。

```python
def add(left: int, right: int = 0) -> int:
    # def：定义函数。
    # left、right：参数名；调用者把数据传进来。
    # : int：类型注解，告诉人和编辑器“希望传 int”；Python 不会自动强制转换。
    # right = 0：默认参数；调用时省略 right，就使用 0。
    # -> int：返回值类型注解；return 的值应该是 int。
    return left + right


add(2, 3)             # 位置参数：left=2，right=3，结果为 5
add(left=2, right=3)  # 关键字参数：按参数名传值，结果同样为 5
add(2)                # 省略 right，使用默认值 0，结果为 2
```

### 0.1 题目中的函数签名怎么读

```python
async def fetch_all(
    fetch: Callable[[str], Awaitable[str]],
    ids: Iterable[str],
    *,
    max_concurrency: int | None = None,
    timeout: float | None = None,
) -> list[str]:
```

从左到右读：

| 写法 | 含义 |
| --- | --- |
| `async def fetch_all` | 定义一个异步函数，调用后得到协程对象 |
| `fetch` | 第一个参数；应当是“接收字符串、异步返回字符串”的函数 |
| `ids` | 第二个参数；可以是列表、元组或生成器等可迭代对象 |
| `*` | 从这里开始只能使用关键字传参，不能只靠位置传入 |
| `max_concurrency=...` | 可选参数，默认值是 `None` |
| `int | None` | 值可以是整数，也可以是 `None` |
| `-> list[str]` | 函数最终返回“字符串列表” |

因此下面两种写法正确，第三种会抛 `TypeError`：

```python
async def demo() -> None:
    await fetch_all(fake, ["a"], max_concurrency=2, timeout=1.0)
    await fetch_all(fetch=fake, ids=["a"], timeout=1.0)
    # await fetch_all(fake, ["a"], 2, 1.0)
    # 错：`*` 后的参数不能按位置传；上面两行必须位于 async def 内。
```

### 0.2 常见类型注解逐个看

```python
name: str = "a"
names: list[str] = ["a", "b"]
maybe_limit: int | None = None
```

- `str` 是字符串类型，`int` 是整数类型，`float` 是小数类型。
- `list[str]` 表示“元素类型为 `str` 的列表”；它不是创建列表的调用。
- `A | None` 表示可选值。`None` 代表“没有设置”，不是字符串 `"None"`。
- 注解主要服务于阅读、IDE 和静态检查；运行时仍可能传入错误类型，所以代码仍需校验。

题目中还会看到这种校验：

```python
if timeout is not None and timeout <= 0:
    raise ValueError("timeout must be positive")
```

- `is not None` 判断“这个变量是否真的有值”，比拿 `==` 比较 `None` 更符合习惯。
- `and` 表示两个条件都成立才进入代码块，并且会从左到右短路判断。
- `<=` 是“小于或等于”；`<` 是“小于”。
- `raise` 立即抛出异常；`ValueError` 表示调用者传入了不合法的值。

参考实现导入的三个抽象类型也可以拆开理解：

```python
from collections.abc import Awaitable, Callable, Iterable

# Callable[[str], Awaitable[str]]
# └────参数类型是 str
#                   └────调用后得到可 await 的对象，完成后产生 str

# Iterable[str]：可以被 for 逐个遍历出 str。
# list、tuple、set、字符串本身、生成器都可能是 Iterable。
```

`from __future__ import annotations` 不是异步关键字。它让类型注解延迟处理，便于写现代类型
语法；删掉它通常也不影响这道题的运行逻辑。

### 0.3 `if`、条件表达式和真值

```python
if max_concurrency is not None:
    semaphore = asyncio.Semaphore(max_concurrency)
else:
    semaphore = None
```

参考实现把同一段写成条件表达式：

```python
semaphore = (
    asyncio.Semaphore(max_concurrency)
    if max_concurrency is not None
    else None
)
```

格式固定为 `值1 if 条件 else 值2`：条件成立取值1，否则取值2。`if not tasks` 利用空列表
的布尔值为假，表示“tasks 为空”；非空列表的布尔值为真。

## 1. `async def`、协程对象和 `await`

把事件循环想成一个只有一名调度员的办公室：每个协程是一个工作单，遇到
`await` 等待网络、定时器等 I/O 时主动让出位置，调度员就可以推进别的工作单。
协程不是线程，也不会自动并行执行 CPU 密集计算；它主要解决“同时等待很多 I/O”。

### 1.1 `async def` 调用后到底得到什么

```python
import asyncio


async def fetch_one(item: str) -> str:
    # async def 定义协程函数。
    print("函数体开始")
    await asyncio.sleep(0.1)
    return item.upper()


coroutine = fetch_one("a")
# 这里只是“调用协程函数”，得到 coroutine 协程对象。
# 函数体里的 print 还没有执行。

result = asyncio.run(coroutine)
# asyncio.run 负责启动事件循环，驱动 coroutine 执行到结束。
# result 得到 "A"。
```

普通函数是“调用就执行”，异步函数是“调用先得到待执行对象”：

```python
def normal() -> str:
    return "done"


async def async_version() -> str:
    return "done"


normal_value = normal()             # 立刻是字符串 "done"
coroutine_value = async_version()   # 是协程对象，不是字符串
```

### 1.2 `await` 的写法和限制

```python
async def main() -> str:
    value = await fetch_one("a")
    # await 后面必须是可等待对象：协程对象、Task 或 Future。
    # 当前协程在这里暂停；fetch_one 完成后，value 接收它的 return 值。
    return value


asyncio.run(main())
```

`await` 只能出现在 `async def` 函数内部。下面是错误写法：

```python
# value = await fetch_one("a")  # SyntaxError：普通模块顶层不能直接 await
# value = await "a"              # TypeError：字符串不是可等待对象
```

在同步入口想运行异步函数，用 `asyncio.run(...)`；在另一个异步函数里，直接 `await ...`。

### 1.3 `asyncio.sleep` 为什么常用于教学

```python
await asyncio.sleep(0.5)  # 等待约 0.5 秒，并在等待期间让出控制权
await asyncio.sleep(0)    # 几乎不等待，但主动让事件循环运行其他任务
```

`sleep` 的参数是 `delay` 秒数；它返回 `None`（除非使用可选的 `result=` 参数）。
参考实现的 fake 使用 `sleep(0)`，只是为了模拟一个会让出控制权的异步 I/O，不代表真实网络请求。

## 2. `asyncio` 里的“函数、协程、Task”三层区别

```python
async def fetch(item: str) -> str:
    await asyncio.sleep(0.1)
    return item.upper()


async def main() -> None:
    coroutine = fetch("a")
    # 第一层：协程对象，描述“将来要执行 fetch('a')”。

    task = asyncio.create_task(coroutine)
    # 第二层：Task，把协程登记到当前事件循环，调度员可以在后台推进它。

    result = await task
    # 第三步：等待 Task 完成并取回 return 的字符串。
    print(result)


asyncio.run(main())
```

可以这样记：

| 对象 | 如何得到 | 是否已登记到事件循环 | 如何拿结果 |
| --- | --- | --- | --- |
| 协程函数 | `async def fetch(...)` | 不是对象，是函数 | 调用它 |
| 协程对象 | `fetch("a")` | 不一定 | `await coroutine` 或交给 `create_task` |
| Task | `asyncio.create_task(coroutine)` | 是 | `await task` |

如果只写 `fetch("a")` 却既不 `await` 也不创建 Task，通常会出现“协程从未等待”的警告，
工作也不会按预期完成。

## 3. 参数传递、`*` 解包和列表推导式

### 3.1 把异步函数作为参数传入

参考实现的 `fetch` 不是某个固定网址函数，而是调用者传入的函数：

```python
async def fake(item: str) -> str:
    await asyncio.sleep(0)
    return item.upper()


# 传入 fake 这个“函数本身”，不要提前调用 fake("a")。
await fetch_all(fake, ["a", "b"])
```

类型 `Callable[[str], Awaitable[str]]` 可以翻译成一句话：
“`fetch` 必须能像 `fetch("a")` 这样调用，并且调用结果可以 `await`，最终得到字符串”。

错误对比：

```python
async def demo() -> None:
    await fetch_all(fake, ["a"])       # 正确：传函数
    # await fetch_all(fake("a"), ["a"])
    # 错误：传入的是协程对象，不再是可调用函数
```

### 3.2 函数签名里的 `*` 与调用时的 `*` 不是一回事

```python
async def f(a, *, timeout=None):
    # 定义处的 *：timeout 只能写成 timeout=...
    ...


await f(1, timeout=2)  # 正确
# await f(1, 2)        # 错误
```

而调用 `gather` 时的 `*tasks` 是“序列解包”：

```python
tasks = [task_a, task_b, task_c]
await asyncio.gather(*tasks)
# 等价于 await asyncio.gather(task_a, task_b, task_c)
```

### 3.3 列表推导式逐步展开

```python
tasks = [
    asyncio.create_task(_fetch_one(fetch, item, semaphore, timeout))
    for item in values
]
```

它等价于更容易初学者阅读的写法：

```python
tasks = []
for item in values:
    task = asyncio.create_task(
        _fetch_one(fetch, item, semaphore, timeout)
    )
    tasks.append(task)
```

先学会普通 `for` 写法，再把它压缩成列表推导式即可。这里的 `item` 每轮取一个 id，
每轮创建一个 Task，最终 `tasks` 是 Task 列表。

## 4. `gather` 方法：参数、返回值和异常

最小写法是：

```python
results = await asyncio.gather(coroutine_a, coroutine_b)
```

常用参数可以记成：

```python
asyncio.gather(*aws, return_exceptions=False)
```

- `*aws`：一个或多个可等待对象；`*` 表示把列表/元组拆成多个位置参数。
- `return_exceptions=False`：默认值。某项抛异常时，`await gather` 会把异常抛出。
- 设为 `True` 时，异常会作为结果列表中的元素返回，不会立即抛出。

返回值是列表，而且位置与传入顺序相同：

```python
async def delayed(value: str, seconds: float) -> str:
    await asyncio.sleep(seconds)
    return value


results = await asyncio.gather(
    delayed("慢", 0.2),
    delayed("快", 0.01),
)
# 即使“快”先结束，results 仍然是 ["慢", "快"]。
```

`gather` 负责等待并收集，不负责限制并发数量；要限制并发，需要额外使用 `Semaphore`。

## 5. 把基础概念放回本题

把事件循环想成一个只有一名调度员的办公室：每个协程是一个工作单，遇到
`await` 等待网络、定时器等 I/O 时主动让出位置，调度员就可以推进别的工作单。
协程不是线程，也不会自动并行执行 CPU 密集计算；它主要解决“同时等待很多 I/O”。

```python
async def fetch_one(item: str) -> str:
    # `async def` 定义的是“协程函数”，不是普通同步函数。
    # 调用 fetch_one("a") 时，函数体不会立刻执行，只得到协程对象。
    await asyncio.sleep(0.1)
    # `await` 暂停当前协程，等待一个可等待对象完成。
    # 等待期间事件循环可以运行其他任务；完成后从这里继续。
    return item.upper()


coroutine = fetch_one("a")
# 现在 coroutine 只是“待执行的工作单”，还没有真正跑起来。

result = asyncio.run(coroutine)
# `asyncio.run` 创建事件循环、运行顶层协程，结束后关闭事件循环并返回结果。
```

常见可等待对象包括协程对象、`Task` 和 `Future`。`await` 后面不能放普通字符串、
整数或普通函数返回值；这些对象没有“异步完成”的协议。

## 6. `gather` 的最小版本

```python
import asyncio


async def fetch_all_simple(fetch, ids):
    # 列表推导式先调用 fetch，得到多个协程对象。
    coroutines = [fetch(item) for item in ids]

    # `*coroutines` 是参数解包：
    # asyncio.gather(*coroutines)
    # 等价于 asyncio.gather(coroutines[0], coroutines[1], ...)。
    # gather 会安排这些可等待对象运行，并在全部完成后返回列表。
    return await asyncio.gather(*coroutines)
```

`gather` 的两个关键行为：

1. 工作可以交错执行，因此总耗时通常接近最慢的一项，而不是所有耗时相加。
2. 返回值按照传入顺序排列，不按照完成先后排列。输入 `['a', 'b']` 就算 `b` 先完成，
   结果仍然是 `[fetch('a') 的结果, fetch('b') 的结果]`。

默认 `return_exceptions=False`：某个子任务抛出异常时，`await gather(...)` 会把异常抛给调用者。
其他子任务不会因为这个参数自动全部取消；如果调用者已经不再关心它们，就需要显式取消并等待，
这正是参考实现外层 `try/except` 的作用。

## 7. 题目中其他 `asyncio` 方法怎么用

### 7.1 `asyncio.run(coro)`：同步程序的总入口

```python
result = asyncio.run(main())
```

| 项目 | 含义 |
| --- | --- |
| 传入参数 | 一个顶层协程对象，例如调用 `main()` 得到的对象 |
| 返回值 | 顶层协程 `return` 的值 |
| 主要工作 | 创建事件循环、运行协程、清理异步生成器和线程池、关闭循环 |
| 使用位置 | 通常只在程序最外层调用一次 |

已经身处异步函数时不要再调用 `asyncio.run`，而应直接 `await`。事件循环正在运行时嵌套
`asyncio.run` 会抛 `RuntimeError`。

### 7.2 `asyncio.create_task(coro)`：把协程登记为 Task

```python
task = asyncio.create_task(fetch("a"))
result = await task
```

| 项目 | 含义 |
| --- | --- |
| `coro` | 必填的协程对象，例如 `fetch("a")`，不能传普通字符串 |
| `name=` | 可选任务名，主要用于调试，例如 `name="fetch-a"` |
| 返回值 | `asyncio.Task` 对象 |
| 前提 | 当前线程中必须有正在运行的事件循环 |

`create_task` 之后任务可以开始推进，但“后台运行”不等于“不用管”。仍应保留 Task 引用，
在正常结束时 `await` 它，在异常/取消时也要回收它。

### 7.3 `asyncio.Semaphore(value)`：控制同时进入的人数

```python
semaphore = asyncio.Semaphore(2)

async with semaphore:
    result = await fetch(item)
```

构造参数 `value` 是初始许可数。`Semaphore(2)` 表示最多两个协程同时进入受保护区域。
`async with semaphore` 可以近似展开为：

```python
await semaphore.acquire()
try:
    result = await fetch(item)
finally:
    semaphore.release()
```

- `acquire()`：没有许可时异步等待，有许可时占用一个许可。
- `release()`：归还许可，是普通同步方法，所以前面不写 `await`。
- `async with`：即使 `fetch` 异常或被取消，也会执行退出逻辑并释放许可。

这里的信号量只限制“同时运行的 fetch 数量”，并不改变 Task 总数。输入一百项仍会创建一百个
Task，只是最多两个能越过 `async with`，其余 Task 等许可。

### 7.4 `asyncio.wait_for(aw, timeout)`：等待，但最多等多久

```python
result = await asyncio.wait_for(fetch("a"), timeout=2.0)
```

| 参数/结果 | 含义 |
| --- | --- |
| `aw` | 要等待的协程或 Task |
| `timeout` | 秒数；`2.0` 表示两秒，`None` 表示不限制 |
| 正常返回 | `aw` 原本的返回值 |
| 超时 | 取消 `aw`，等待取消完成，然后抛 `TimeoutError` |

参考实现把 `wait_for` 放在 `_fetch_one` 内，所以每个 id 都有自己的计时器。如果想给整个批次
设置总超时，应把 `wait_for` 套在 `fetch_all(...)` 外面：

```python
results = await asyncio.wait_for(
    fetch_all(fetch, ids),
    timeout=5.0,
)
```

### 7.5 `task.cancel()`：发出取消请求

```python
task.cancel()
try:
    await task
except asyncio.CancelledError:
    print("任务已取消")
```

`cancel()` 是普通方法，不需要 `await`。它通常返回布尔值，表示取消请求是否成功发出；
它不会在这一行瞬间删除任务。事件循环下一次推进 Task 时，会在协程的等待点注入
`CancelledError`。因此“调用 cancel”与“任务已经结束”是两件事，后面仍要 `await task`。

### 7.6 `list`、`zip`、`dict` 在这里做什么

```python
keys = list(ids)
pairs = zip(keys, values, strict=True)
result = dict(pairs)
```

- `list(ids)`：遍历 `ids`，把元素保存为可重复读取的列表。
- `zip(keys, values, strict=True)`：按位置配对；两边长度不同就抛 `ValueError`。
- `dict(...)`：把 `(key, value)` 对转换成字典；重复 key 由后面的值覆盖。

这三步是普通 Python 数据处理，与 asyncio 无关。

## 8. 参考实现逐行注释

```python
from __future__ import annotations
# 让类型注解延迟求值。这样 `Callable[[str], Awaitable[str]]` 等注解不会在定义函数时
# 立刻创建运行时对象，也能更方便地引用尚未定义的类型。

import asyncio
# 标准库异步工具：事件循环、Semaphore、wait_for、create_task、gather 等都在这里。

from collections.abc import Awaitable, Callable, Iterable
# `Callable[[str], Awaitable[str]]`：fetch 是“接收 str、返回可等待对象”的函数。
# `Iterable[str]`：ids 可以是 list、tuple、生成器等可迭代对象，不要求支持下标。


async def _fetch_one(
    fetch: Callable[[str], Awaitable[str]],
    item: str,
    semaphore: asyncio.Semaphore | None,
    timeout: float | None,
) -> str:
    # 下划线开头表示模块内部辅助函数；它把“一项”的治理规则集中在一个地方。
    # `A | None` 是 Python 3.10+ 的联合类型，表示参数可以是 A 或 None。

    async def call() -> str:
        # 嵌套协程函数把“是否需要信号量”与真正的 fetch 调用包起来。
        if semaphore is None:
            # 没有设置上限时，直接调用上游；`await` 等待这一个 id 的结果。
            return await fetch(item)

        async with semaphore:
            # `async with` 是异步上下文管理器语法。
            # 进入时等待一个许可；离开时自动释放许可，即使 fetch 抛异常或被取消。
            return await fetch(item)

    if timeout is not None:
        # `wait_for(awaitable, seconds)` 给这一次 call 设置超时。
        # 超时会取消内部 call，并向外抛出 TimeoutError。
        return await asyncio.wait_for(call(), timeout)

    # timeout=None 表示不设置计时器，直接等待 call 完成。
    return await call()


async def fetch_all(
    fetch: Callable[[str], Awaitable[str]],
    ids: Iterable[str],
    *,
    max_concurrency: int | None = None,
    timeout: float | None = None,
) -> list[str]:
    # `*` 后面的参数只能用关键字传入：
    # fetch_all(fetch, ids, max_concurrency=2)，避免把 2、1.0 的含义写反。
    # 返回值是与输入一一对应的字符串列表。

    values = list(ids)
    # 先物化 Iterable：
    # 1. 生成器只可消费一次，后面还要用同一批 id；
    # 2. 固定顺序，gather 才能把结果和输入位置对应起来。

    if max_concurrency is not None and max_concurrency < 1:
        # `and` 要求两个条件都为真；0 或负数没有意义，立即报告调用错误。
        raise ValueError("max_concurrency must be positive")

    if timeout is not None and timeout <= 0:
        # 超时时间必须大于 0；非法参数在创建任务前失败，避免留下半成品任务。
        raise ValueError("timeout must be positive")

    semaphore = (
        asyncio.Semaphore(max_concurrency)
        if max_concurrency is not None
        else None
    )
    # Semaphore(n) 内部有 n 个许可；同时最多 n 个 call 能进入 `async with`。
    # None 表示不限制并发，不创建信号量。

    tasks = [
        asyncio.create_task(_fetch_one(fetch, item, semaphore, timeout))
        for item in values
    ]
    # `create_task` 把协程对象包装成 Task，并注册到当前事件循环。
    # 任务一旦创建，就可以和当前 fetch_all 协程交错运行。

    if not tasks:
        # 空输入直接返回；也避免对空列表调用 gather 的不必要开销。
        return []

    try:
        # `*tasks` 解包成 gather(task0, task1, ...)。
        # gather 返回的顺序与 tasks 顺序相同，所以这里天然保留输入顺序。
        return list(await asyncio.gather(*tasks))
    except BaseException:
        # `CancelledError` 继承自 BaseException，而不是普通 Exception。
        # 捕获 BaseException 才能同时覆盖：调用方取消、单项异常、超时等出口。
        for task in tasks:
            # cancel 只是“请求取消”，不会同步终止任务。
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)
        # 必须再次 await，确认每个任务都处理完取消请求。
        # return_exceptions=True 把异常作为结果收集，避免清理阶段又抛出新异常。
        raise
        # 不写异常对象，裸 raise 会重新抛出原来的异常/取消信号。


async def fetch_dict(
    fetch: Callable[[str], Awaitable[str]],
    ids: Iterable[str],
    *,
    max_concurrency: int | None = None,
    timeout: float | None = None,
) -> dict[str, str]:
    # 这是一个薄包装：批量抓取仍由 fetch_all 负责，自己只负责“列表 -> 字典”。
    keys = list(ids)
    # 先保存 keys，因为 ids 可能是一次性生成器，后面还要 zip。

    values = await fetch_all(
        fetch,
        keys,
        max_concurrency=max_concurrency,
        timeout=timeout,
    )
    # 关键字参数透传给 fetch_all；不需要重复实现并发、超时和清理逻辑。

    return dict(zip(keys, values, strict=True))
    # zip 把第 i 个 key 和第 i 个 value 配对；strict=True 要求两边长度相等。
    # dict 遇到重复 key 时后一个赋值覆盖前一个，这就是题面要求的行为。
```

## 9. 取消和超时到底发生了什么

```text
┌─fetch_all──────────────────────────────────────────────┐
│ values = list(ids) → 校验参数 → 创建 N 个 Task         │
└──────────────────────────────┬─────────────────────────┘
                               │ await gather(*tasks)
             ┌─────────────────┼─────────────────┐
             ▼                 ▼                 ▼
       Task(item-0)       Task(item-1)       Task(item-2)
             │                 │                 │
       wait_for(call)     wait_for(call)     wait_for(call)
             │                 │                 │
       等 Semaphore       等 Semaphore       等 Semaphore
             └───────────────┬─┴─────────────────┘
                             ▼
                    await fetch(item)

发生异常/超时/外部取消
          │
          ▼
  except BaseException
          │
  task.cancel() × N
          │
  await gather(..., return_exceptions=True)
          │
  裸 raise：把原始异常交给调用者
```

注意三个容易混淆的点：

- `timeout` 是每个 `_fetch_one` 的单项超时，不是整个批次共用的总时限。
- `Semaphore` 限制的是进入 `async with` 的数量；等待许可本身也会被 `wait_for` 计时。
- `cancel()` 不是“立即杀死线程”，而是给协程发送取消请求；协程在下一个可取消的
  `await` 处收到 `CancelledError`，所以必须 `await gather(...)` 等待清理真正结束。

## 10. 达到某种效果时怎么写

```python
# 效果：同时等待多个异步调用，并保留输入顺序
results = await asyncio.gather(*(fetch(item) for item in ids))

# 效果：最多同时跑 3 个上游请求
limit = asyncio.Semaphore(3)
async with limit:
    result = await fetch(item)

# 效果：单次调用最多等待 2 秒
result = await asyncio.wait_for(fetch(item), timeout=2.0)

# 效果：启动后台任务，并在结束时取得结果
task = asyncio.create_task(fetch(item))
result = await task

# 效果：函数被取消时，不留下后台任务
try:
    return await asyncio.gather(*tasks)
except BaseException:
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    raise
```

## 11. 最小可运行自检

```python
import asyncio


async def fake(item: str) -> str:
    await asyncio.sleep(0)  # 让出一次控制权，模拟异步 I/O
    return item.upper()


async def demo() -> None:
    assert await fetch_all(fake, ["a", "b"], max_concurrency=1) == ["A", "B"]
    assert await fetch_dict(fake, ["a", "a"]) == {"a": "A"}
    assert await fetch_all(fake, []) == []


asyncio.run(demo())
```

运行方式：`uv run python exercise_07_async_bounded_fetch_answer/solution.py`。
