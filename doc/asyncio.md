# asyncio 核心体系总结（现代写法）

> 适用版本：Python 3.11+（推荐 3.12，与本项目 `pyproject.toml` 一致）。
> 标注 **【补充】** 的小节是原始笔记未覆盖、但实际工程中高频使用的 API。
> 文中完整示例（含 `main()` 的代码块）均可独立复制运行，只依赖标准库，不依赖网络与外部服务；个别「语法」小块仅展示调用形态。

`asyncio` 的核心运作体系由**事件循环（Event Loop）**、**协程（Coroutine）**、**任务（Task）**与**可等待对象（Awaitable）**构成。在 Python 中，所有异步调用的本质都是将可挂起的函数打包成对象，交由单线程的事件循环调度。

---

## 1. 程序生命周期与入口

### `asyncio.run(coro, *, debug=False)`

* **语法**：`asyncio.run(main())`
* **含义**：整套异步程序的总开关。它负责创建全新的事件循环、执行传入的主协程直至返回、取消并等待所有残留的后台任务，最后销毁事件循环并释放资源。
* **工程规则**：
  * 一个线程**同一时刻只能有一个运行中的事件循环**。`asyncio.run()` 通常只在 `if __name__ == "__main__":` 下作为程序唯一入口；前后顺序多次调用是允许的（每次都会新建并销毁一个循环）。
  * 绝不能在已经运行事件循环的上下文（如 FastAPI 接口、Jupyter Notebook、已有协程内部）再次调用 `asyncio.run()`，否则抛出 `RuntimeError: asyncio.run() cannot be called from a running event loop`。
  * 排查「程序卡在哪」时可以加 `debug=True`：过慢的回调、创建后从未 await 的协程等都会打印警告。

```python
import asyncio


async def main():
    print("事件循环已启动")
    await asyncio.sleep(0.5)  # 非阻塞休眠：挂起自己，把 CPU 让给其他任务
    return "OK"


if __name__ == "__main__":
    result = asyncio.run(main())
    print(f"执行结果: {result}")
```

### `asyncio.get_running_loop()`【补充】

* **语法**：`loop = asyncio.get_running_loop()`
* **含义**：获取**当前线程正在运行的事件循环**对象，是协程内部拿到 loop 的现代标准方式。若当前线程没有正在运行的循环，直接抛出 `RuntimeError: no running event loop`，**绝不隐式新建**。
* **与旧 API `asyncio.get_event_loop()` 的区别（为什么必须换掉旧写法）**：
  * 旧写法在主线程从未设置过循环时会**隐式创建一个未启动的新循环**并返回：轻则泄漏资源（`ResourceWarning: unclosed event loop`，默认被警告过滤器吞掉，需 `-W default` 或 `-X dev` 才保证可见），Python 3.12 起此路径还会先发出 `DeprecationWarning`；而一旦当前循环被清空（`asyncio.run()` 退出时会执行 `set_event_loop(None)`），它又变成直接抛 `RuntimeError`——同一个 API 两种结局，行为取决于调用历史，极难排查。Python 3.14 起统一为：无当前循环直接抛 `RuntimeError`。
  * 新写法「有则返回、无则报错」，行为完全确定。新代码一律用它；程序最外层入口仍然交给 `asyncio.run()`。
* **工程规则**：
  * 只能在协程内部或被循环调度的回调中调用；模块顶层调用必抛 `RuntimeError`。
  * 事件循环是**线程绑定**的：只有运行它的那个线程能拿到。在 `to_thread` 的工作线程里调用同样会报错；跨线程协作应事先把 loop 传出去，用 `asyncio.run_coroutine_threadsafe(coro, loop)` 把任务投递回主循环。
  * 不要把 loop 缓存到全局长期使用——`asyncio.run()` 每次都会创建并销毁新循环，缓存的旧循环是已关闭的死对象。
  * 类型标注：函数签名中接收 loop 的参数标注为 `asyncio.AbstractEventLoop`（`get_running_loop()` 的返回类型就是它）。

```python
import asyncio


def sync_compute(n: int) -> int:
    return sum(i * i for i in range(n))  # 同步计算（量极小仅作演示；真正的大计算应改用进程池，见 §5）


async def main():
    # 协程内部：拿到当前线程正在运行的事件循环
    # （若在模块顶层调用，会直接抛 RuntimeError: no running event loop）
    loop = asyncio.get_running_loop()

    # 用途一：loop.time() —— 循环自带的单调时钟，用于精确计时
    start = loop.time()
    await asyncio.sleep(0.1)
    print(f"计时: {loop.time() - start:.2f}s")

    # 用途二：loop.call_later() —— 0.5 秒后由事件循环执行一次回调
    loop.call_later(0.5, lambda: print("call_later: 定时回调触发"))

    # 用途三：loop.run_in_executor() —— 把同步函数交给线程池执行
    # （asyncio.to_thread() 的底层就是它；None 表示使用默认线程池）
    result = await loop.run_in_executor(None, sync_compute, 100_000)
    print(f"线程池计算结果: {result}")

    await asyncio.sleep(0.6)  # 等 call_later 到点触发，否则回调还没跑程序就退出了


asyncio.run(main())
```

---

## 2. 任务并发与调度

### `asyncio.create_task(coro, *, name=None)`

* **语法**：`task = asyncio.create_task(coro, name="task_1")`
* **含义**：将普通协程立即包装成 `Task` 对象，并**登记注册到事件循环中**。一旦当前主流程遇到 `await` 出让 CPU，该任务就会自动并发执行。
* **关键区别（Coroutine vs Task）**：
  * 直接写 `await fetch()` 是**顺序串行等待**。
  * 写 `task = asyncio.create_task(fetch())` 是**立即启动后台并发**，后续再 `await task` 只是领取它的终态返回值。
* **两条铁律**：
  * 只能在事件循环运行期间（即协程内部）调用；在模块顶层直接调用会抛 `RuntimeError: no running event loop`。
  * 事件循环对 Task 只保留**弱引用**：没有变量引用的任务可能执行到一半被垃圾回收。纯后台任务必须存入集合保存强引用。

```python
import asyncio
import time


async def worker(n: int):
    await asyncio.sleep(1)
    return f"任务 {n} 完成"


async def main():
    start = time.perf_counter()

    # 两个任务此刻已登记进事件循环（主流程遇到 await 让出 CPU 后即开始并发执行）
    t1 = asyncio.create_task(worker(1))
    t2 = asyncio.create_task(worker(2))

    # 这两行只是领取结果，总耗时约 1 秒而非 2 秒
    res1 = await t1
    res2 = await t2
    print(res1, res2, f"耗时: {time.perf_counter() - start:.2f}s")


asyncio.run(main())
```

> **避坑要点**：Python 的垃圾回收机制（GC）可能会回收未被引用的 Task。如果创建的任务不打算立即 `await`（例如纯后台运行），务必将其保存在全局集合中，防止任务执行到一半被 GC 强行回收销毁。

### Task 终态查询与完成回调【补充】

* **语法**：`task.done()`、`task.result()`、`task.exception()`、`task.cancelled()`、`task.add_done_callback(cb)`；`asyncio.current_task()`、`asyncio.all_tasks()`
* **含义**：`create_task` 返回的 `Task` 不只是「等结果用的句柄」，它自带一整套终态查询与回调工具，是构建**后台任务登记表**的标准零件（本项目练习 13 的后台任务表、练习 51 的活动任务登记用的正是这套工具）：
  * `done()`：任务是否已结束（成功、失败、取消都算结束）。
  * `result()`：取返回值。未结束时调用抛 `InvalidStateError`；已取消抛 `CancelledError`；任务失败则**重抛原异常**。
  * `exception()`：取异常对象（未结束同样抛 `InvalidStateError`），成功时返回 `None`（对已取消的任务调用会抛 `CancelledError`）。
  * `cancelled()`：是否因取消而结束（失败不算取消）。
  * `add_done_callback(cb)`：任务到达终态时由事件循环调用 `cb(task)`。回调必须是**同步函数**，写成 `async def` 不会真正执行，只会留下一句 `RuntimeWarning: coroutine ... was never awaited`。
* **与 §6「异常无人认领」的关系**：调用 `result()` 或 `exception()` 都算「认领」了异常，会抑制 `Task exception was never retrieved` 警告——这正是后台任务登记表在完成回调里安全地读 `exception()`/`result()` 而无需 await 的原因。
* **`asyncio.current_task()`**：返回当前正在执行的协程对应的 Task（若当前不在任何 Task 中则返回 `None`）。典型用途：常驻服务把自己的 Task 登记进活动集合，供优雅停机时统一 `cancel()`。
* **`asyncio.all_tasks()`**：返回当前循环中所有未完成 Task 的快照。
* **类型标注**：`Task` 支持泛型，如 `asyncio.Task[str]`、`dict[str, asyncio.Task[str]]`。

```python
import asyncio


async def work(delay: float, fail: bool = False) -> str:
    await asyncio.sleep(delay)
    if fail:
        raise RuntimeError("工作失败")
    return "done"


def on_done(task: asyncio.Task[str]) -> None:
    # 终态回调：必须是同步函数（写成 async def 不会真正执行）
    if task.cancelled():
        print(f"[{task.get_name()}] 被取消")
    elif task.exception() is not None:      # exception()：成功时返回 None
        print(f"[{task.get_name()}] 失败: {task.exception()!r}")
    else:
        print(f"[{task.get_name()}] 成功: {task.result()}")


async def main():
    ok = asyncio.create_task(work(0.2), name="ok-job")
    bad = asyncio.create_task(work(0.1, fail=True), name="bad-job")
    ok.add_done_callback(on_done)           # 成功/失败/取消都会触发
    bad.add_done_callback(on_done)

    me = asyncio.current_task()             # main 自己也被包装成了 Task
    print(f"当前任务名: {me.get_name()}")
    print(f"未完成任务数: {len(asyncio.all_tasks())}")   # main + 两个 job

    await asyncio.gather(ok, bad, return_exceptions=True)  # 只等终态，不向上抛

    print(f"ok-job 结束了吗: {ok.done()}")                # True
    print(f"bad-job 是被取消的吗: {bad.cancelled()}")     # False：是失败，不是取消
    try:
        bad.result()                        # 对失败任务调 result() 会重抛原异常
    except RuntimeError as e:
        print(f"bad.result() 重抛: {e!r}")


asyncio.run(main())
```

### `asyncio.gather(*aws, return_exceptions=False)`

* **语法**：`results = await asyncio.gather(coro1(), coro2())`
* **含义**：并发运行多个可等待对象，并**按照传入参数的原始顺序**，将所有协程的返回值收集为一个列表返回。
* **核心参数**：
  * `return_exceptions=False`（默认）：任意一个任务抛出异常，整个 `await gather(...)` 会立刻向上抛出该异常。注意：**其余任务不会被取消**，仍会在后台跑完，只是调用者提前感知到失败。
  * `return_exceptions=True`：捕获异常并视其为普通返回值存入结果列表。此时需要手动遍历结果，用 `isinstance(item, Exception)` 判断。
* **补充**：更底层的 `asyncio.wait()` 支持 `FIRST_COMPLETED` / `FIRST_EXCEPTION` 等自定义等待策略，日常业务优先使用 `gather` / `TaskGroup`。

```python
import asyncio


async def fetch_api(url: str, delay: float):
    await asyncio.sleep(delay)  # 模拟网络耗时
    if "bad" in url:
        raise ValueError(f"接口报错: {url}")
    return f"数据: {url}"


async def main():
    urls = ["api/user", "api/bad_request", "api/order"]
    tasks = [fetch_api(u, 0.5) for u in urls]

    # return_exceptions=True：保证某个任务挂了不会击崩整个批量处理
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for res in results:
        if isinstance(res, Exception):
            print(f"[失败] 捕获到异常: {res}")
        else:
            print(f"[成功] 得到数据: {res}")


asyncio.run(main())
```

### `asyncio.TaskGroup()`（Python 3.11+，结构化并发首选）

* **语法**：
  ```python
  async with asyncio.TaskGroup() as tg:
      t1 = tg.create_task(coro1())
      t2 = tg.create_task(coro2())
  ```

* **含义**：Python 3.11 引入的**结构化并发标准方式**。它保证代码块离开 `async with` 作用域时，内部所有子任务必然全部执行完毕，彻底杜绝孤儿任务泄漏。
* **错误熔断机制**：如果任何一个子任务抛出异常（或 `async with` 主体本身抛异常），`TaskGroup` 会**立即自动取消组内其余所有还在运行的子任务**，并将所有错误聚合成一个 `ExceptionGroup` 抛出。
* **取结果**：`tg.create_task()` 返回的就是 `Task` 对象，在 `async with` 块之外调用 `.result()` 即可拿到返回值。

```python
import asyncio


async def job(idx: int, delay: float):
    await asyncio.sleep(delay)
    if idx == 2:
        raise RuntimeError("任务 2 崩溃")
    print(f"Job {idx} 执行完毕")
    return idx


async def main():
    # 正常路径：离开 async with 时所有子任务必然已完成
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(job(1, 0.2))
        t2 = tg.create_task(job(3, 0.3))
    print(f"正常路径结果: {t1.result()}, {t2.result()}")

    # 异常路径：任务 2 先崩溃 -> 长任务 1 被连带取消 -> 错误聚合成异常组
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(job(1, 2.0))   # 耗时最长，会被熔断取消
            tg.create_task(job(2, 0.5))   # 0.5 秒后崩溃，触发整组取消
    except* RuntimeError as eg:           # Python 3.11+ 语法：拆解异常组
        print(f"捕获到结构化并发异常: {eg.exceptions}")


asyncio.run(main())
```

### `asyncio.as_completed(aws, *, timeout=None)`

* **语法**：`for finished in asyncio.as_completed(tasks): res = await finished`
* **含义**：迭代器，接收一组任务，**谁先完成就立即先产出谁**，不需要等所有人都跑完。若设置 `timeout` 且超时，迭代时会抛出 `TimeoutError`。
* **适用场景**：UI 流式更新、多节点测速选最优、结果即时落地消费。

```python
import asyncio
import random


async def worker(name: str):
    duration = random.uniform(0.5, 2.0)
    await asyncio.sleep(duration)
    return f"【{name}】耗时 {duration:.2f}s"


async def main():
    tasks = [worker(f"节点-{i}") for i in range(4)]

    # 哪个任务先做完，就先处理哪个
    for finished in asyncio.as_completed(tasks):
        result = await finished
        print(f"收到就绪数据: {result}")


asyncio.run(main())
```

> **并发选型速记**：日常默认用 `TaskGroup`；要按入参顺序收集结果或容忍部分失败用 `gather`；后台独立任务用 `create_task`（保存强引用 + 最终 await）；流式消费用 `as_completed`。

---

## 3. 时间控制与超时

### `asyncio.sleep(delay, result=None)`

* **语法**：`await asyncio.sleep(1.5)`
* **含义**：**非阻塞式休眠**。调用后立即挂起当前协程，将 CPU 控制权主动归还给事件循环，让给其他就绪任务执行；倒计时结束后由事件循环重新唤醒。
* **严正禁忌**：绝对不要在 `async def` 内部调用同步的 `time.sleep()`！`time.sleep()` 会挂起整个操作系统线程，导致事件循环无法轮询，所有并发协程全部被定身。
* **计时规范**：测量耗时一律用 `time.perf_counter()`（单调高精度时钟），不要用 `time.time()`（会受系统校时跳变影响）。

### `asyncio.timeout(delay)`（3.11+ 首选）与 `asyncio.wait_for(aw, timeout)`

* **语法**：
  * Python 3.11+ 推荐：`async with asyncio.timeout(3.0): await coro()`
  * 旧写法（3.10 及以前兼容）：`await asyncio.wait_for(coro(), timeout=3.0)`
* **含义**：设置超时阈值。若在指定秒数内目标操作未完成，事件循环会向被等待的协程注入 `CancelledError`，并对外抛出 `TimeoutError`（3.11 起 `asyncio.TimeoutError` 已与内置 `TimeoutError` 合并为同一个异常）。
* **为什么首选 `asyncio.timeout`**：上下文管理器可以**罩住一整段逻辑里的任意多个 `await`**，而 `wait_for` 只能包住单个可等待对象，表达力差得多。

```python
import asyncio


async def slow_query():
    print("发起耗时查询...")
    await asyncio.sleep(5)  # 模拟耗时 5 秒的外部服务
    return "查询成功"


async def main():
    # 现代首选：上下文管理器罩住整段逻辑
    try:
        async with asyncio.timeout(1.0):
            await slow_query()
    except TimeoutError:
        print("asyncio.timeout: 接口超时被终止")

    # 旧写法仍然可用，但只能包住单个 await
    try:
        await asyncio.wait_for(slow_query(), timeout=1.0)
    except TimeoutError:
        print("wait_for: 接口超时被强行终止")


asyncio.run(main())
```

---

## 4. 并发控制与同步原语

### `asyncio.Semaphore(value)`

* **语法**：`sem = asyncio.Semaphore(10)`；`async with sem:`
* **含义**：**异步信号量**。限制同时访问某一受限资源的最大并发协程数（例如爬虫并发度、数据库最大连接数）。超过限制的任务会在 `async with sem` 处挂起排队。

```python
import asyncio

sem = asyncio.Semaphore(3)  # 最多 3 个协程同时工作


async def crawl(page_id: int):
    async with sem:  # 抢不到配额就在这里排队等待
        print(f">>> 爬取第 {page_id} 页（占用配额）")
        await asyncio.sleep(1)  # 模拟 I/O 耗时
        print(f"<<< 爬取第 {page_id} 页结束（释放配额）")


async def main():
    await asyncio.gather(*(crawl(i) for i in range(8)))


asyncio.run(main())
```

### `asyncio.Lock()`

* **语法**：`lock = asyncio.Lock()`；`async with lock:`
* **含义**：**异步互斥锁**。单线程虽然不存在多线程那种内存层面的数据竞争，但当一段代码包含 `await`（即存在让出控制权的中途断点）时，可能发生逻辑层面的竞态条件（Check-then-Act Bug）。`Lock` 确保整段复合业务逻辑原子执行。

```python
import asyncio

balance = 100
lock = asyncio.Lock()


async def deduct_money(amount: int):
    global balance
    async with lock:
        current = balance          # 读取状态
        await asyncio.sleep(0.1)   # 模拟异步校验；不加锁，别的协程会在此插队拿到旧值
        balance = current - amount # 写回状态


async def main():
    # 加锁：两次扣款串行生效，余额 -20
    # 不加锁：两次都基于 100 计算再互相覆盖，第二次扣款丢失，余额 40
    await asyncio.gather(deduct_money(60), deduct_money(60))
    print(f"最终余额: {balance}")


asyncio.run(main())
```

### `asyncio.Event()`【补充】

* **语法**：`event = asyncio.Event()`；`await event.wait()`；`event.set()` / `event.clear()`
* **含义**：**跨任务信号灯**。多个协程可以挂起等待同一个事件，`set()` 一次性唤醒全部等待者，`clear()` 复位等待下一轮。
* **典型场景**：服务就绪通知（初始化完成后放行全部工作协程）、优雅停机（收到退出信号后 `set()`，各协程自行收尾退出）。

```python
import asyncio


async def waiter(event: asyncio.Event, name: str):
    await event.wait()  # 挂起，直到事件被 set
    print(f"{name} 收到信号，开始干活")


async def main():
    event = asyncio.Event()
    t1 = asyncio.create_task(waiter(event, "服务A"))
    t2 = asyncio.create_task(waiter(event, "服务B"))

    await asyncio.sleep(1)  # 模拟初始化
    print("主流程初始化完成，广播放行")
    event.set()             # 同时唤醒所有等待者

    await asyncio.gather(t1, t2)


asyncio.run(main())
```

### `asyncio.Queue()`【补充】

* **语法**：`q = asyncio.Queue(maxsize=0)`；`await q.put(x)` / `x = await q.get()`；`await q.join()` 配合 `q.task_done()`
* **含义**：**协程间安全的生产者-消费者通道**。默认不限制长度；`maxsize > 0` 时队列满则 `put` 挂起，天然实现背压（backpressure）。
* **收尾协议**：消费者每处理完一条调用 `task_done()`，生产者 `await q.join()` 等到「全部处理完毕」再退出。（Python 3.13 新增 `q.shutdown()`，可直接叫停队列让等待者退出。）

```python
import asyncio


async def producer(q: asyncio.Queue[int]):
    for i in range(5):
        await asyncio.sleep(0.1)  # 模拟生产耗时
        await q.put(i)
        print(f"生产: {i}")
    await q.join()  # 阻塞到 5 条数据全部被消费完成


async def consumer(q: asyncio.Queue[int]):
    while True:  # 常驻消费循环
        item = await q.get()
        await asyncio.sleep(0.2)  # 模拟消费耗时
        print(f"消费: {item}")
        q.task_done()  # 通知队列：这一条处理完了


async def main():
    q: asyncio.Queue[int] = asyncio.Queue()
    consumers = [asyncio.create_task(consumer(q)) for _ in range(2)]

    await producer(q)  # 返回时数据已全部消费完

    for c in consumers:  # 消费者是常驻循环，主动取消收尾
        c.cancel()
    await asyncio.gather(*consumers, return_exceptions=True)


asyncio.run(main())
```

### `asyncio.Barrier(parties)`【补充，Python 3.11+】

* **语法**：`barrier = asyncio.Barrier(3)`；`await barrier.wait()`
* **含义**：**集结点**。凑够 `parties` 个协程之前人人挂起，到齐后同时放行，且屏障可循环复用（放行后自动进入下一轮）。
* **典型场景**：仿真分阶段推进、压测前「各就位、同时开火」。

```python
import asyncio


async def phase_worker(barrier: asyncio.Barrier, name: str):
    print(f"{name} 到达集结点，等待同伴")
    await barrier.wait()  # 最后一人到达前，人人挂起
    print(f"{name} 同时起跑")


async def main():
    barrier = asyncio.Barrier(3)  # 3 个协程到齐才放行
    async with asyncio.TaskGroup() as tg:
        tg.create_task(phase_worker(barrier, "A"))
        tg.create_task(phase_worker(barrier, "B"))
        tg.create_task(phase_worker(barrier, "C"))


asyncio.run(main())
```

---

## 5. 阻塞代码解耦

### `asyncio.to_thread(func, /, *args, **kwargs)`（Python 3.9+）

* **语法**：`result = await asyncio.to_thread(blocking_func, arg1, kw=arg2)`
* **含义**：将**同步阻塞式函数**（如旧 SDK 的 `requests.get()`、同步文件 I/O、轻量 CPU 计算）自动派发给后台**内置线程池**运行。它返回一个可等待对象，主事件循环可以 `await` 它，**主循环的单线程不会被该阻塞调用卡死**。
* **补充**：真正的 CPU 密集型大计算应使用进程池（`loop.run_in_executor(ProcessPoolExecutor(), ...)`）绕开 GIL；`to_thread` 主要解决 I/O 阻塞与旧同步库的兼容问题。

```python
import asyncio
import time


def blocking_task(n: int) -> int:
    time.sleep(1)  # 同步阻塞 1 秒：若直接在协程里调用会卡死整个事件循环
    return n * 2


async def ticker():
    for _ in range(5):
        print("事件循环仍在流畅跳动...")
        await asyncio.sleep(0.2)


async def main():
    # 同步函数扔进后台线程执行；ticker 证明主循环没有被卡住
    result, _ = await asyncio.gather(
        asyncio.to_thread(blocking_task, 21),
        asyncio.create_task(ticker()),
    )
    print(f"同步任务计算结果: {result}")


asyncio.run(main())
```

---

## 6. 取消与异常治理【补充】

### `CancelledError` 与清理规范

* `task.cancel()` 请求取消：目标协程会在下一个 `await` 断点收到 `asyncio.CancelledError`。
* **`CancelledError` 继承自 `BaseException`**（Python 3.8+），因此 `except Exception` 不会误吞它。
* 规范：捕获它只为做清理，清理完必须 `raise` 重新抛出，否则任务会「假装成功」；兜底清理优先放在 `finally` 中。

```python
import asyncio


async def cleanup_demo():
    try:
        await asyncio.sleep(10)  # 模拟长任务
    except asyncio.CancelledError:
        print("任务被取消：先做清理再上抛")
        raise  # 必须重新抛出，让任务状态正确变为「已取消」
    finally:
        print("finally：释放连接 / 关闭文件等兜底清理")


async def main():
    t = asyncio.create_task(cleanup_demo())
    await asyncio.sleep(0.5)
    t.cancel()  # 发出取消请求
    try:
        await t
    except asyncio.CancelledError:
        print("main: 确认任务已取消")


asyncio.run(main())
```

### `asyncio.shield(aw)`

* **语法**：`await asyncio.shield(task)`
* **含义**：**防连带取消**。当外层等待被取消或超时时，只有「等待」本身被终止，被罩住的 Task 继续在后台执行完毕。
* **典型场景**：支付提交、关键落库等「宁可超时返回，也不能中途打断」的操作——超时先响应调用方，后台等它真正完成。

```python
import asyncio


async def critical_save():
    await asyncio.sleep(1)  # 模拟关键落盘
    print("关键落盘完成")
    return "saved"


async def main():
    task = asyncio.create_task(critical_save())
    try:
        async with asyncio.timeout(0.5):  # 外层只等 0.5 秒
            await asyncio.shield(task)    # 超时只取消等待本身，task 继续跑
    except TimeoutError:
        print("等待超时，但保存任务未被取消，仍在后台执行")

    result = await task  # 稍后仍能领到最终结果
    print(f"最终结果: {result}")


asyncio.run(main())
```

### 铁律：Task 异常必须有人认领

* `create_task` 出来的任务若抛出异常而无人 `await`，异常**不会**中断程序，只会等到该 Task 对象被垃圾回收时才打印一条 `Task exception was never retrieved` 警告（无引用的任务可能在运行途中就触发回收，有引用的可能拖到程序退出），极易被漏看。
* 解法：后台任务保存引用并最终 `await`；或交给 `TaskGroup` 管理，异常必然以 `ExceptionGroup` 的形式浮出水面。

```python
import asyncio


async def boom():
    await asyncio.sleep(0.1)
    raise ValueError("后台任务挂了")


async def main():
    t = asyncio.create_task(boom())
    # 错误示范：不保存引用也不 await ——
    #   1) 任务可能被 GC 半路回收；2) 异常要等 Task 被 GC 时才打一条警告（无引用时可能在运行途中），极易漏掉。

    # 正确做法：最终 await 它，让异常及时暴露
    try:
        await t
    except ValueError as e:
        print(f"捕获后台任务异常: {e}")


asyncio.run(main())
```

---

## 常用 API 职责对照速查

| API / 方法 | 核心职责 | 是否阻塞事件循环 | 典型工程用途 |
| --- | --- | --- | --- |
| `asyncio.run()` | 启动/清理整个事件循环 | 阻塞主线程直到结束 | 程序最外层入口，全局唯一 |
| `asyncio.get_running_loop()` | 获取当前线程运行中的循环 | 否（立即返回 loop） | 协程内拿 loop 做定时回调、线程池调度 |
| `asyncio.create_task()` | 投递协程进事件循环 | 否（立即返回 Task） | 后台独立任务（保存引用并最终 await） |
| `task.done()/result()/exception()` 等 | 查询任务终态、挂完成回调 | 否（立即返回） | 后台任务登记表、结果查询 |
| `asyncio.current_task()` / `all_tasks()` | 获取当前任务 / 全部未完成任务 | 否（立即返回） | 服务登记自身任务、优雅停机统一取消 |
| `asyncio.gather()` | 按入参顺序收集并发结果 | 否（内部异步并发） | 批量发起请求聚合返回值 |
| `asyncio.TaskGroup()` | 结构化并发管理（3.11+） | 否（退出上下文时等待） | 生产级高可靠任务管理首选 |
| `asyncio.as_completed()` | 谁先完成先产出谁 | 否 | 流式更新、多节点选优 |
| `asyncio.sleep()` | 异步挂起让出 CPU | 否 | 模拟网络延迟、定时轮询 |
| `asyncio.timeout()` | 超时保护控制（3.11+） | 否 | 防止外部不可控服务卡死本端 |
| `asyncio.wait_for()` | 给单个 await 包超时（旧式写法） | 否 | 兼容 Python 3.10 及更早版本 |
| `asyncio.Semaphore()` | 限制最大并发配额 | 否（超额时挂起排队） | 防爬虫封禁、保护数据库连接池 |
| `asyncio.Lock()` | 异步互斥锁 | 否 | 保护含 await 的复合业务逻辑 |
| `asyncio.Event()` | 广播信号唤醒等待者 | 否 | 就绪通知、优雅停机 |
| `asyncio.Queue()` | 生产者-消费者通道 | 否 | 流水线解耦、背压控制 |
| `asyncio.Barrier()` | 集结点，到齐才放行（3.11+） | 否 | 分阶段同步、同时开火 |
| `asyncio.shield()` | 保护任务不被连带取消 | 否 | 不可中断的关键提交/落盘 |
| `asyncio.to_thread()` | 逃逸执行同步阻塞代码 | 否（后台转交子线程） | 兼容老旧同步 SDK、同步文件 I/O |

---

## 现代写法速记

1. 入口只写一个 `asyncio.run()`，绝不在已运行循环的上下文中嵌套调用。
2. 需要当前循环对象时用 `asyncio.get_running_loop()`；不要用会隐式新建循环的旧 `get_event_loop()`（3.12 起发弃用警告，3.14 起直接报错）。
3. 并发默认 `TaskGroup`；按序收集结果或容忍部分失败用 `gather(return_exceptions=True)`；后台独立任务用 `create_task`；流式消费用 `as_completed`。
4. 超时默认 `async with asyncio.timeout(...)`，`wait_for` 仅用于兼容 Python 3.10 及更早版本。
5. 多任务并发失败用 `except*` 拆解 `ExceptionGroup`。
6. 异步代码里永远不写 `time.sleep()`；I/O 型同步阻塞交给 `asyncio.to_thread()`，CPU 密集型计算改用进程池。
7. 捕获 `CancelledError` 只为做清理，清理完必须 `raise` 回去；兜底清理放 `finally`。
8. 任何 `create_task` 出来的任务都必须被最终 `await`（或交给 TaskGroup），杜绝无人认领的异常与被 GC 回收的孤儿任务。
