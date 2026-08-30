# 题目 08：`asyncio.Queue`、生产者/消费者与 worker pool

这份笔记对应参考实现
`exercise_08_async_queue_pipeline_answer/solution.py`。核心思想是：生产者把工作放进
队列，消费者从队列取走工作；队列负责暂存和唤醒，`task_done/join` 负责确认工作真的做完。

## 0. 先看懂函数、参数和类型

### 0.1 普通函数的定义与调用

```python
def convert(value: str, upper: bool = False) -> str:
    # value 是必填参数；upper 是可选参数，默认 False。
    # -> str 表示预期返回字符串；类型注解不会自动做类型转换。
    if upper:
        return value.upper()
    return value


convert("hello")              # 位置传参，返回 "hello"
convert("hello", True)        # 两个位置参数，返回 "HELLO"
convert(value="hello", upper=True)  # 关键字传参，按参数名赋值
```

题目里的 `process_queue` 可以用同样方式读：

```python
async def process_queue(
    items: Iterable[str],
    handler: Callable[[str], Awaitable[str]],
    workers: int = 2,
    queue_size: int = 0,
) -> list[str]:
```

- `items`：输入数据，任何能被 `for` 遍历的字符串集合都可以。
- `handler`：处理一条字符串的异步函数，调用形式是 `await handler(value)`。
- `workers=2`：默认创建两个消费者。
- `queue_size=0`：默认无界队列；在 asyncio 中 `maxsize <= 0` 都表示不设上限。
- `-> list[str]`：最终返回字符串列表。

调用时可以只使用必填参数，也可以覆盖默认值：

```python
await process_queue(["a", "b"], upper)
await process_queue(
    items=["a", "b"],
    handler=upper,
    workers=3,
    queue_size=10,
)
```

这两个参数传法等价；第二种更长，但当参数较多时不容易把位置写错。

### 0.2 类型注解拆开看

```python
from collections.abc import Awaitable, Callable, Iterable

items: Iterable[str]
# 可以 for item in items；list、tuple、生成器都符合。

handler: Callable[[str], Awaitable[str]]
# Callable[[str], ...]：它接收一个 str 参数。
# Awaitable[str]：调用结果可以 await，await 完成后得到 str。

job: tuple[int, str]
# 一个二元组，第一个元素是 int，下标；第二个元素是 str，实际值。

maybe_job: tuple[int, str] | None
# 这个变量要么是工作元组，要么是 None（sentinel 结束标记）。
```

注解只是在代码中表达“约定”，不会像数据库约束一样自动拦截错误。真正的边界检查仍要靠
`if` 和 `raise ValueError(...)`。

例如参数校验可以逐词读成：

```python
if workers < 1 or queue_size < 0:
    raise ValueError("workers must be positive and queue_size non-negative")
```

- `if`：条件为真时执行缩进块。
- `or`：任意一个条件为真就进入缩进块。
- `raise ValueError(...)`：立即终止当前函数，并把“参数不合法”交给调用者处理。

### 0.3 可迭代对象、列表、元组的差别

```python
values = ["a", "b"]          # list：可修改，可按下标访问
pair = (0, "a")               # tuple：固定的一组值，常用于一条 job
source = (str(i) for i in range(3))  # generator：逐个产生，通常只能消费一次

for value in values:
    print(value)
```

`values = list(items)` 的意义是把可能的一次性生成器保存下来，随后既能计算长度、又能按下标
写入结果。不是所有 `Iterable` 都支持 `len` 或 `values[index]`，所以先转成 list 很常见。

## 1. `async def` 与 `await` 的基础

```python
import asyncio


async def upper(value: str) -> str:
    # async def 定义异步函数；调用 upper("a") 只得到协程对象。
    await asyncio.sleep(0)
    # await 暂停当前协程，等待 sleep 完成；期间事件循环可以运行其他任务。
    return value.upper()


async def main() -> None:
    result = await upper("a")
    # 在另一个 async def 中，用 await 取得异步函数的返回值。
    print(result)


asyncio.run(main())
# 同步程序的顶层入口用 asyncio.run 启动事件循环。
```

### 1.1 `create_task` 与 `gather` 在 worker pool 中的角色

```python
task = asyncio.create_task(upper("a"))
# 参数是协程对象；返回一个 Task，并把它登记给当前事件循环。
result = await task
# await Task，等待它完成并取得 return 值。

results = await asyncio.gather(task_a, task_b)
# 一次等待多个 Task，返回列表；列表顺序与传入顺序一致。
```

`create_task` 负责“启动/登记”，`await` 负责“等待并取结果”，`gather` 负责“同时等待一组”。
worker pool 先用列表推导式创建多个 `consumer` Task，再由每个 Task 反复 `get` 队列中的工作。

这几个写法不要混淆：

```python
upper("a")                         # 协程对象，还没有被等待
await upper("a")                   # 只能在 async def 内使用
asyncio.run(upper("a"))            # 同步顶层启动并等待
asyncio.create_task(upper("a"))    # 登记为后台 Task，稍后 await 它
```

如果把 `upper("a")` 直接传给同步函数，或者忘记 `await`/`create_task`，代码通常不会按预期
执行，还可能出现 `coroutine was never awaited` 警告。

## 2. `asyncio.Queue` 的 API 和参数

### 2.1 创建队列：`Queue(maxsize=0)`

```python
queue = asyncio.Queue()          # 默认 maxsize=0，无界队列
queue = asyncio.Queue(maxsize=2) # 最多暂存 2 项，形成背压
```

`maxsize` 是容量参数：大于 0 时队列满了，`await queue.put(...)` 会等待；小于等于 0 时不因
容量阻塞。队列是 FIFO，但这只保证取出的顺序，不保证多个 worker 的完成顺序。

### 2.2 四个最重要的方法

```python
await queue.put(item)
# 放入 item。队列满时挂起，直到有空位；成功后未完成计数 +1。

item = await queue.get()
# 取出并返回最早入队且尚未取走的 item。队列空时挂起。

queue.task_done()
# 告诉队列：“刚才 get 的这一项已经处理完”。这是同步方法，不写 await。

await queue.join()
# 等待所有 put 的项目都各自 task_done；计数归零后才继续。
```

`put/get` 可能等待，所以是异步方法；`task_done` 只是修改计数器，立即完成；`join` 可能需要
等待 worker，因此是异步方法。每一次成功 `get` 必须且只能对应一次 `task_done`：

```text
put × 3  → 未完成数 3
get + task_done → 未完成数 2
get + task_done → 未完成数 1
get + task_done → 未完成数 0
join 返回
```

还可以用非阻塞版本做对比：

```python
queue.put_nowait(item)  # 满时立即抛 asyncio.QueueFull，不会等待
item = queue.get_nowait()  # 空时立即抛 asyncio.QueueEmpty，不会等待
```

本题主要练 `await queue.put/get`，因为它们能在背压或暂时无消息时把控制权交还给事件循环。

## 3. 本题会反复出现的普通 Python 语法

### 3.1 `for`、`range` 和 `_`

```python
for value in ["a", "b"]:
    print(value)

for index in range(0, 5, 2):
    print(index)  # 依次打印 0、2、4

for _ in range(3):
    print("重复三次")
```

`range(start, stop, step)` 包含 start、不包含 stop；`_` 只是惯例名称，表示“不关心这个循环值”。

### 3.2 `enumerate` 和元组解包

```python
for index, value in enumerate(["a", "b"]):
    print(index, value)  # (0, "a")，(1, "b")

job = (3, "hello")
index, value = job
# 把元组的两个元素分别赋给 index 和 value。
```

worker pool 把下标和字符串一起放进队列，就是为了处理完成顺序乱掉后还能按下标归位。

### 3.3 列表切片和列表推导式

```python
values = ["a", "b", "c", "d"]
values[1:3]  # 得到 ["b", "c"]，左闭右开

upper_values = [value.upper() for value in values]
# 等价于：
upper_values = []
for value in values:
    upper_values.append(value.upper())
```

### 3.4 `try/finally` 与 `return`

```python
async def consumer() -> None:
    job = await queue.get()
    try:
        if job is None:
            return  # 先准备返回，但 finally 仍然一定会执行
        await handler(job)
    finally:
        queue.task_done()
```

`finally` 用于必须执行的收尾动作，例如释放资源、归还信号量、调用 `task_done`。即使 `try`
中 `return`、抛异常或收到取消请求，也会先执行 `finally`。

### 3.5 `None` 作为 sentinel

```python
job: tuple[int, str] | None
if job is None:
    return
```

`None` 在这里不是业务数据，而是特殊结束标记。只要真实 job 永远是元组，就可以安全地区分：
元组表示“还有工作”，`None` 表示“消费者退出”。有几个 worker，就要放几个 sentinel。

## 4. 队列是什么

可以把 `asyncio.Queue` 想成一个异步传送带：

```text
生产者                         队列                         消费者
items ── await queue.put(job) ──► [job0, job1, job2] ──► await queue.get()
                                      │                         │
                                      └── task_done() ◄──────────┘
                                                     │
                                   queue.join() 等待未完成计数归零
```

它和普通 `queue.Queue` 的区别是操作本身可被 `await`，适合在同一个事件循环中连接多个
异步协程。`asyncio.Queue` 默认 FIFO，但多个消费者完成工作的先后顺序不一定和入队顺序相同。

## 5. `collect`：一个生产者、一个消费者

```python
async def collect(items: Iterable[str]) -> list[str]:
    # 创建一个无界 FIFO 队列。类型参数表示：普通消息是 str，结束标记是 None。
    queue: asyncio.Queue[str | None] = asyncio.Queue()

    for item in items:
        # put 把消息放入队列；这里队列无界，通常不会因为容量而阻塞。
        await queue.put(item)

    # None 是 sentinel（哨兵值），表示“前面的消息全部入队，后面没有新消息了”。
    # 真实消息的类型是 str，因此 None 可以安全地作为结束标记。
    await queue.put(None)

    result: list[str] = []
    # `:=` 是海象运算符：先把 await queue.get() 的结果赋给 item，
    # 再判断 item 是否不是 None。它等价于“先 get，再 while 判断”。
    while (item := await queue.get()) is not None:
        result.append(item)
        # 每取出并处理一个真实消息，就把 Queue 的“未完成任务数”减 1。
        queue.task_done()

    # while 条件取到了 sentinel；sentinel 也是一次 put，也必须 task_done。
    queue.task_done()

    # join 会等待内部计数器归零：每次 put 加 1，每次 task_done 减 1。
    # 如果漏掉 task_done，join 会一直等待；多调用一次则会抛 ValueError。
    await queue.join()
    return result
```

这里 `put` 与 `get` 都使用 `await`，是因为在有界队列中它们可能等待：队列满时 `put` 等待
空位，队列空时 `get` 等待新消息。当前实现先全部入队、再取出，所以是“异步 API 的顺序使用”，
并没有同时创建生产者 task 和消费者 task；这是题面基础版本刻意保持的简单形态。

## 6. `collect_batches`：切片批处理

```python
async def collect_batches(
    items: Iterable[str], batch_size: int = 2
) -> list[list[str]]:
    # batch_size 代表每批最多多少条；0 或负数会让 range 步长非法。
    if batch_size < 1:
        raise ValueError("batch_size must be positive")

    values = list(items)
    # 把任意 Iterable 物化成列表，便于按下标切片，也保证只消费一次生成器。

    return [
        values[index : index + batch_size]
        for index in range(0, len(values), batch_size)
    ]
    # range(0, 5, 2) 产生 0、2、4；切片得到 [0:2]、[2:4]、[4:6]。
    # 最后一批不足 batch_size 时，Python 切片会自然返回剩余元素。
```

这一版没有真的使用 `asyncio.Queue`，而是用列表切片得到等价的批次结果；这是参考答案选择
的最小实现。若目标是练习“批量从队列取出”，需要另写一个消费者循环，在每批中多次 `get`，
并对每条消息调用 `task_done`。

## 7. worker pool：多个消费者并行处理

```python
async def process_queue(
    items: Iterable[str],
    handler: Callable[[str], Awaitable[str]],
    workers: int = 2,
    queue_size: int = 0,
) -> list[str]:
    # workers 是消费者数量；queue_size 是队列容量。
    # asyncio.Queue(maxsize=0) 的含义是“无界”，不是容量为零。
    if workers < 1 or queue_size < 0:
        raise ValueError("workers must be positive and queue_size non-negative")

    values = list(items)
    # 先固定输入顺序，并为每条工作分配稳定的下标。

    queue: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(
        maxsize=queue_size
    )
    # 队列中的普通元素是 (index, value)，None 仍然用作 sentinel。

    results: list[str | None] = [None] * len(values)
    # 预先开好与输入等长的槽位。worker 完成第 index 项时写 results[index]，
    # 所以即使完成顺序乱了，最后也能恢复输入顺序。

    async def consumer() -> None:
        # 每个 worker 都运行同一份消费者协程。
        while True:
            job = await queue.get()
            # 队列为空时在这里挂起，事件循环可以运行其他 worker 或生产者。

            try:
                if job is None:
                    # 读到一个 sentinel 就退出当前 worker。
                    # 外层会放入与 workers 数量相同的 sentinel，保证每个 worker 都能结束。
                    return

                index, value = job
                # 元组解包：把 (下标, 字符串) 分别绑定到两个局部变量。
                results[index] = await handler(value)
                # handler 是异步函数参数；await 期间该 worker 让出事件循环。
            finally:
                # 无论正常完成、handler 抛异常，还是 worker 被取消，
                # 只要成功 get 过一项，就必须恰好调用一次 task_done。
                queue.task_done()

    tasks = [
        asyncio.create_task(consumer())
        for _ in range(workers)
    ]
    # `_` 表示循环变量不会被后续使用；每次 create_task 都注册一个独立 worker。

    try:
        for job in enumerate(values):
            # enumerate(values) 产生 (0, values[0])、(1, values[1])……
            # 有界队列满时，await queue.put(job) 会等待空位，这就是背压。
            await queue.put(job)

        for _ in tasks:
            # 每个 worker 一个结束标记；不能只放一个，否则其他 worker 会永远等待 get。
            await queue.put(None)

        # 等待所有普通 job 和 sentinel 都被取走并 task_done。
        await queue.join()

        # join 只说明队列计数归零，不等于 worker task 已经被回收；
        # gather 会等待它们退出，并把 worker 内部异常交给调用者。
        await asyncio.gather(*tasks)

        # 类型契约规定 handler 返回 str，因此这里过滤掉初始化用的 None 后就是结果列表。
        return [value for value in results if value is not None]
    except BaseException:
        # BaseException 包含 asyncio.CancelledError；普通 except Exception 抓不到取消。
        for task in tasks:
            # cancel 发出取消请求，要求每个 worker 尽快结束。
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)
        # 等待所有 worker 真正结束，并把取消/异常收集起来，避免留下 pending task。
        raise
        # 把原始异常或取消信号继续交给 process_queue 的调用者。
```

## 8. 为什么要“下标 + results”

假设输入是 `['a', 'b', 'c']`，`b` 的 handler 只需 0.01 秒，`a` 需要 0.1 秒：

```text
入队顺序： (0, 'a') → (1, 'b') → (2, 'c')
完成顺序：      (1, 'b') → (2, 'c') → (0, 'a')
写入位置： results[1]     results[2]     results[0]
最终返回： ['A', 'B', 'C']
```

如果直接 `append`，得到的会是完成顺序，而不是题目要求的输入顺序。预分配列表再按 index
写入，是比“完成后排序”更直接的做法。

## 9. 背压、sentinel 和计数器的完整链路

```text
┌─process_queue──────────────────────────────────────────┐
│ 校验 workers/queue_size                                │
│ values = list(items)                                   │
│ 创建 Queue(maxsize) + results + N 个 worker Task       │
└──────────────────────────┬─────────────────────────────┘
                           │ await queue.put(job)
          队列满 ──────────┤────────── 队列未满
             │             │                 │
             ▼             │                 ▼
       生产者挂起，等待    │          继续入队（背压结束）
       worker 取走空位     │
                           ▼
             N 个 worker 竞争 await queue.get()
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
       普通 (index, value)             None sentinel
             │                           │
       await handler(value)              return 退出
             │
       results[index] = output
             │
       finally: queue.task_done()
                           │
                           ▼
       await queue.join() → await gather(*tasks) → 返回有序结果
```

`join` 的计数规则必须牢记：

```python
await queue.put(job)   # 未完成计数 +1
job = await queue.get() # 取出，但计数仍未归零
await handler(value)    # 真正处理工作
queue.task_done()       # 未完成计数 -1
await queue.join()      # 等计数变为 0
```

## 10. 达到某种效果时怎么写

```python
# 效果：把一个异步函数批量并发执行
results = await asyncio.gather(*(handler(item) for item in items))

# 效果：创建固定数量的消费者
workers = [asyncio.create_task(consumer()) for _ in range(3)]

# 效果：限制队列容量，让生产者在队列满时等待（形成背压）
queue = asyncio.Queue(maxsize=10)
await queue.put(job)

# 效果：告诉消费者“不再有新工作”
await queue.put(None)

# 效果：等待所有已入队工作处理完
await queue.join()

# 效果：取消并回收一组任务
for task in tasks:
    task.cancel()
await asyncio.gather(*tasks, return_exceptions=True)
```

## 11. 最小可运行自检

```python
import asyncio


async def upper(value: str) -> str:
    await asyncio.sleep(0)  # 主动让出一次控制权，模拟异步处理
    return value.upper()


async def demo() -> None:
    assert await collect(["a", "b"]) == ["a", "b"]
    assert await collect_batches(["a", "b", "c"], 2) == [["a", "b"], ["c"]]
    assert await process_queue(["a", "b"], upper, workers=2) == ["A", "B"]


asyncio.run(demo())
```

运行方式：`uv run python exercise_08_async_queue_pipeline_answer/solution.py`。

## 12. 真实限制

参考实现已经覆盖题面要求的正常路径、背压和取消清理，但它是教学版，有一个要记住的边界：
如果 worker 在消费到 sentinel 之前因 `handler` 异常退出，专门给它的 sentinel 会留在队列中，
`queue.join()` 的未完成计数无法归零；若生产者此时还因有界队列已满而阻塞在
`await queue.put(job)`，异常也要等到外层超时/取消才会显现。这是“worker 异常、sentinel、join”
没有被并行监控造成的时序问题，不是 `Queue` 的正常语义。生产代码通常会把生产者也做成独立 task，
使用 `asyncio.wait`/`TaskGroup` 监控任一 task 的异常，一旦失败就取消生产者和其他 worker，再回收
全部 task。`collect` 被外部取消时也没有任务池可清理，这是基础版本刻意省略的部分。

教学上可先用下面的最小思路记忆这个改进方向（不是本题参考实现的替换代码）：

```python
# 生产者、worker 都是 Task；任何一方失败，都能立刻取消另一方。
producer = asyncio.create_task(produce())
workers = [asyncio.create_task(consumer()) for _ in range(worker_count)]
done, pending = await asyncio.wait(
    [producer, *workers],
    return_when=asyncio.FIRST_EXCEPTION,
)
for task in pending:
    task.cancel()
await asyncio.gather(*pending, return_exceptions=True)
```
