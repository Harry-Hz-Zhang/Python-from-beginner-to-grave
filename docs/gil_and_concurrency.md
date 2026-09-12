# GIL 与现代并发调度总结

> 适用版本：Python 3.12（与本项目 `pyproject.toml` 一致），并对照 3.13 / 3.14 的新变化。
> 文中所有完整示例均在本机 Python 3.12.10（带 GIL 的常规构建）实测通过，只依赖标准库；
> 涉及 free-threaded（无 GIL）构建的行为描述来自官方文档口径，本机无法直接复现，均已标注。
> 协程 / 事件循环的完整 API 细节见同目录 `asyncio.md`，本文聚焦 GIL 与线程、进程层面的并发。

---

## 1. 先纠正最大的误解：GIL 并没有被「去掉」

**Python 到今天为止，默认构建仍然带 GIL。** 所谓「去掉 GIL」，准确含义是：从 3.13 起，官方多提供了一种**单独安装的构建（build）**，叫 **free-threaded 构建**（可执行文件名带 `t` 后缀，如 `python3.14t`）。装普通的 Python，得到的还是有 GIL 的版本。

时间线：

| 版本 | 年份 | 与 GIL 相关的变化 |
| --- | --- | --- |
| ≤ 3.11 | — | 只有带 GIL 的常规构建，想多核并行只能用多进程 |
| 3.12 | 2023 | 引入**永生对象**（见 §3.2）和「每解释器一个 GIL」（仅 C-API，普通用户用不到），都是在为去 GIL 铺路 |
| 3.13 | 2024 | 出现实验性的 free-threaded 构建（`python3.13t`），官方称单线程会「显著变慢」（社区实测约 35–40%），明确不建议生产使用 |
| 3.14 | 2025 | free-threaded 构建升级为**官方支持**（PEP 779），单线程开销降到约 5–10%（因平台与编译器而异）；**但默认构建仍然带 GIL**，Linux 发行版 / conda / Docker 官方镜像默认装的也还是带 GIL 的版本 |

官方的长期方向是让 free-threaded 构建最终成为默认，但**没有承诺任何具体版本号**。在这之前，「写 Python 就没有 GIL」这个说法不成立。

**自查你手上的是哪种构建**（本机 3.12 运行，输出见注释）：

```python
import sys
import sysconfig

# Py_GIL_DISABLED 是最可靠的判断信号：
#   free-threaded 构建返回 1；常规构建返回 None
gil_disabled = sysconfig.get_config_var("Py_GIL_DISABLED")
print(f"Py_GIL_DISABLED: {gil_disabled}")          # 本机 3.12 输出: None —— 常规构建，GIL 存在

# 3.13+ 的构建还可以问解释器「GIL 现在真的开着吗」；
# 老版本常规构建没有这个属性，所以用 getattr 兜底
is_gil_enabled = getattr(sys, "_is_gil_enabled", None)
print(f"_is_gil_enabled: {is_gil_enabled}")        # 本机 3.12 输出: None —— 该函数不存在

if gil_disabled:
    print("结论: free-threaded 构建（无 GIL）")
else:
    print("结论: 常规构建（带 GIL）")              # 本机走这条分支
```

---

## 2. GIL 到底是什么，它到底「保护」了什么

这一节是全文最重要的认知基础：**搞不清 GIL 保护什么，就答不对「去掉之后怎么办」**。

### 2.1 一个比喻

把一个 Python 进程想成一间办公室，里面可以同时坐很多员工（线程是真的操作系统线程，从来都是）。GIL 是办公室里**唯一的一支笔**：谁拿着笔，谁才能干活（执行 Python 字节码）；笔只有一支，所以同一时刻只有一个员工在干活。

两个推论：

* 员工去**打电话**（等网络 I/O）、**等快递**（等磁盘 I/O）时，会把笔放下，别人可以拿笔干活——所以「多线程做 I/O 并发」一直是有效的；
* 十个员工**同时打算盘**（纯 Python 计算）时，笔还是只有一支，轮流用——所以「多线程做 CPU 密集计算」一直快不起来。

### 2.2 为什么会有 GIL：引用计数

Python 的事件记录方式：每个对象身边挂一块**记事板（引用计数）**，写着「现在有多少个名字在指着我」。多一个名字指它就 +1，少一个就 -1；**减到 0，对象立刻被回收**。

```python
import sys

values = [10, 20, 30]
print(sys.getrefcount(values))   # 2 —— 变量 values 算 1 个；多出来的 1 是 getrefcount 传参时的临时引用

alias = values                   # 又一个名字指向同一块记事板
print(sys.getrefcount(values))   # 3

del alias                        # 名字消失
print(sys.getrefcount(values))   # 2
```

问题在于：**「读板 → 加减 → 写回」不是一步完成的**。两个线程同时改同一块记事板，可能都读到旧值、各自 +1、先后写回——本该是 3 的计数变成了 2。计数一旦算错，对象要么被提前回收（还有人在用就被销毁，程序崩溃），要么永远减不到 0（内存泄漏）。

GIL 的原始使命就是解决这个：同一时刻只允许一个线程执行字节码，记账就不会被并发打乱。它顺手还保护了 CPython 自己的内部数据（字典、列表的内部结构等）。**代价是所有 Python 代码都被串行化了。**

> 顺带一提：在 free-threaded 构建上，`getrefcount` 可能返回「对不上直觉」的值——由延迟计数机制（见 §3.2）可直接推知，也侧面说明内部记账方式真的换了。

### 2.3 关键澄清：GIL 保证的是「单条指令」，不是「你的逻辑」

GIL 的保护粒度是**单条字节码指令**（Python 解释器内部的最小执行单元）。而一句 `counter += 1` 会编译成多条指令：

```python
import dis

counter = 0


def increment():
    global counter
    counter += 1


dis.dis(increment)
# 关键指令如下（3.12 实际输出的首尾还有 RESUME / RETURN_CONST 两行框架指令，此处省略）：
#   LOAD_GLOBAL    counter   ← 第一步：读出旧值
#   LOAD_CONST     1         ← 第二步：准备加数
#   BINARY_OP      +=        ← 第三步：相加
#   STORE_GLOBAL   counter   ← 第四步：写回新值
```

**读写之间有任何空隙，就可能被别的线程插队**——这和「记事板被并发涂改」是同一个问题，只不过这次发生在你的业务代码里。用一个「读 → 让出 → 写回」形状的实验验证（**全程带着 GIL、在普通 3.12 上运行**）：

```python
import threading
import time

counter = 0


def work():
    global counter
    for _ in range(50_000):
        current = counter     # 第一步：读
        time.sleep(0)         # 第二步：主动让出执行权（模拟读写之间任何耗时动作）
        counter = current + 1 # 第三步：基于旧值写回


threads = [threading.Thread(target=work) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print(f"期望: {50_000 * 4}")  # 期望: 200000
print(f"实际: {counter}")     # 本机多次实测稳定在 5 万附近（每次略有波动）——约四分之三的更新被同伴覆盖丢失
```

**四个线程带着 GIL 跑，20 万次自增只剩约 5 万。** 这就是本文最重要的结论：

> **GIL 从来没有保证过「你的数据安全」。它只保证解释器自己的每条小指令不碎。凡是「读一下、想一想、写回去」的复合逻辑，无论有没有 GIL，都需要你自己加锁。**

**一个危险的假象**：把上面 demo 改成最朴素的 `counter += 1`，在带 GIL 的 3.12 上实测**一次都不丢**（哪怕把线程切换间隔压到 1 微秒）。原因很偶然：常规构建的线程切换只发生在特定安全点（如循环跳回、函数调用处），恰好不落在 `+=` 的几条指令中间。**这是运气，不是承诺**——同样的代码在 free-threaded 构建上会大量丢失更新（`+=` 的几条指令之间没有任何锁，这是从指令层面直接可推的结果）。如果你的并发正确性建立在「测试时没丢数据」上，它随时可能塌。

### 2.4 GIL 管不到的两件事

* **I/O 等待**：线程发起网络 / 磁盘请求后立刻**放下 GIL** 去睡觉，响应回来再申请。所以网络爬虫、调用外部 API 这类场景，多线程在 GIL 时代就是有效的。
* **C 扩展的重计算**：numpy 大矩阵运算、hashlib 摘要这类 C 代码，执行时主动释放 GIL。真正吃 CPU 的是 C 层，不受 GIL 约束。

记住这两条，§4 讨论「效率变没变」时答案就清楚了。

---

## 3. free-threaded 构建：去掉 GIL 之后，并发问题是怎么解决的

这是最核心的问题。答案分两半：**解释器自己的安全**（CPython 工程师解决的）和**你的数据安全**（只能你自己解决，而且本来就该你解决）。

### 3.1 先分清两个层面

| 层面 | 问题 | 谁负责 |
| --- | --- | --- |
| 解释器内部 | 引用计数不被打乱、dict/list 内部结构不改坏、垃圾回收不扫到一半被改 | CPython 工程师，用下面 §3.2 的机制替代 GIL |
| 你的业务数据 | 「读-改-写」复合逻辑不被插队、缓存字典不被写脏 | **你自己**，用 `threading.Lock` / `queue.Queue` 等工具（§3.3） |

GIL 的迷惑性在于它**顺手**把第一层和第二层都「罩」了一下——很多人因此以为第二层也是它管的。§2.3 的实验已经证明：第二层它从来没管好。

### 3.2 解释器内部的四套替代机制

GIL 走后留下四摊活，free-threaded 构建用四套机制分别接住：

**① 冻结最热的记账对象（永生对象，3.12 起所有构建都有）**
`True` / `False` / `None` / 小整数 / 内部单例这些对象被到处共享，是记事板竞争的重灾区。做法：给它们发**永久通行证**——引用计数直接冻结为「不死」，永远不加减、永远不回收。最高频的竞争源就此消失。

**② 改造记账方式（偏置计数 + 延迟计数，3.13t 起两招配合使用）**
剩下的对象仍要计数，但不能每改一次都做昂贵的同步。两招配合：

* **偏置计数**：每块记事板拆成两栏——「户主」栏只有创建该对象的线程能免锁快速加减，「访客」栏供其他线程走**原子操作**慢通道（原子操作：硬件保证「不可被插队」的指令，多核同步的基本手段）。多数对象只被创建它的线程使用，快路径覆盖绝大多数场景。
* **延迟计数**：模块、函数这类被全程序共享的「大热门」对象，干脆不逐次记账——临时传递产生的加减攒成「欠账」，交给垃圾回收周期兜底结算；3.14 进一步扩大了这类对象的范围。

**③ 共享设施前挂锁（每个对象自带一把小锁）**
原来的模式是「全公司一支笔」；现在每人有自己的笔（各线程执行字节码），但**共用设施**（某个 dict 的内部结构）仍然不能同时被两个人改。CPython 的做法是给**每个对象头部嵌一把极小的锁**——只占 1 字节、没发生争抢时几乎零成本，真排起队来才分配「排队名单」，所以「每个对象一把锁」并不会让内存爆炸。配套的**临界区**（一段「进去就必须独占」的代码）机制还规定了：要同时改两个对象时，按内存地址从低到高的固定顺序加锁，避免两个线程互相等对方手里的锁（死锁）。

**④ 定期大扫除（stop-the-world 停顿）**
记账攒下的「欠账」和循环垃圾（互相引用导致计数减不到 0 的对象群）需要集中审计，而审计要求「全世界安静一瞬」：所有线程在安全点暂停（通常亚毫秒级），**触发回收的那个线程**趁此集中核对，然后放行。另外，free-threaded 构建的内存分配默认改用 **mimalloc**（微软开源的分配器，把堆划分成少数几个独立内存域——例如可被回收的对象单独一堆——从源头减少分配路径上的争抢）。

**这一整套的代价**：记事板分栏、原子操作、锁的获取与排队都要花钱，这就是单线程开销的来源——3.13t 社区实测约慢 35–40%；3.14t 官方口径约 5–10%（因平台与编译器而异：macOS arm64 最好可到 1–3%，x86-64 Linux 偏上限）。另外 C 扩展必须显式适配并重新编译（装包时认准带 `t` 标签的 wheel——wheel 是 Python 的二进制安装包，`cp314t` 即「3.14 的 free-threaded 版」）；numpy 等主流库已支持，长尾库还在补。

### 3.3 你的数据：从此真的要自己加锁（其实一直都该加）

把 §2.3 丢掉约四分之三更新的实验加上一把 `threading.Lock`——**只加锁，其余一行不动**：

```python
import threading
import time

counter = 0
lock = threading.Lock()


def work():
    global counter
    for _ in range(50_000):
        with lock:                # 与 §2.3 的唯一区别：整段「读-改-写」被锁保护
            current = counter     # 进入临界区后，同伴的锁申请只能排队
            time.sleep(0)
            counter = current + 1


threads = [threading.Thread(target=work) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print(f"期望: {50_000 * 4}")      # 期望: 200000
print(f"实际: {counter}")         # 实测: 200000 —— 一个不丢
```

这就是「GIL 去掉之后怎么解决并发问题」在用户侧的完整答案：**没有什么新魔法，就是你早就该用的锁和队列**——`threading.Lock` 保护共享状态、`queue.Queue` 在线程间传数据（队列自带锁）、`asyncio.Lock` / `asyncio.Queue` 对应协程世界（见 `asyncio.md` §4）。

free-threaded 构建对用户侧仅有的「让步」是：dict、list 等内置类型的**单个操作**（如 `d[k] = v`、`lst.append(x)`）内部有锁，不会把容器本身改坏；但 `d[k] += 1` 这种读-改-写复合操作依旧竞态，依旧要你自己的锁。（注意：这是当前实现的现状，不是语言层面的承诺；官方明确建议不要依赖内置类型的内部锁，该加的锁永远自己加。）

### 3.4 一句话总结这一节

> GIL 的角色本来是「一支全公司共用的笔，顺手挡住了绝大多数低级事故」。free-threaded 构建把这支笔换成了每人一支笔 + 四套精细的内部管理机制；**你的数据从「碰巧被罩着」变成「明明白白裸奔」**——正确的应对不是怀念那支笔，而是把本来就欠的锁补上。

---

## 4. 效率到底变没变高：分三种情况诚实回答

### 情况一：多线程跑纯 Python 的 CPU 密集代码——唯一发生质变的场景

先看现状（本机 3.12，带 GIL）：

```python
import threading
import time


def spin(n: int) -> int:
    total = 0
    for i in range(n):    # 纯 Python 计算，完全不碰 I/O
        total += i
    return total


N = 5_000_000

start = time.perf_counter()
spin(N)
spin(N)
serial = time.perf_counter() - start

start = time.perf_counter()
threads = [threading.Thread(target=spin, args=(N,)) for _ in range(2)]
for t in threads:
    t.start()
for t in threads:
    t.join()
threaded = time.perf_counter() - start

print(f"串行: {serial:.2f}s, 双线程: {threaded:.2f}s")
# 本机实测: 串行 0.58s, 双线程 0.55s —— 双线程毫无加速（多次运行谁快谁慢都不意外，
# 差距在百分之几十以内），两份计算仍然轮流用「那一支笔」
```

在带 GIL 的构建上，多线程跑 CPU 密集代码**从来就不快**。在 free-threaded 构建上，这是唯一质变的场景：两个线程真的同时在两个核上执行字节码，多数负载可接近线性加速（官方口径，本机无法复现）。

**但注意**：如果今天就要在常规构建上吃多核，正解仍然是**进程池**——每个进程有独立的解释器和内存空间，天然各有一支笔，绕开 GIL 是多进程的老本行：

```python
import time
from concurrent.futures import ProcessPoolExecutor


def crunch(n: int) -> int:
    total = 0
    for i in range(n):
        total += i
    return total


if __name__ == "__main__":  # Windows 上多进程用 spawn 方式启动，会重新导入本文件，这行保护必不可少
    n = 20_000_000

    start = time.perf_counter()
    crunch(n)
    crunch(n)
    serial = time.perf_counter() - start

    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(crunch, [n, n]))
    pooled = time.perf_counter() - start

    print(f"串行: {serial:.2f}s, 进程池: {pooled:.2f}s")
    # 本机实测: 串行 2.80s, 进程池 1.95s —— 计算部分真并行了；
    # 若没快到两倍，是进程启动和数据搬运的开销，计算量越大占比越小
```

代价是：进程间不共享内存（数据要序列化传输——把对象转成字节流送过去、对面再还原），启动和通信都有成本。**「线程共享内存但要锁，进程不共享内存但免锁」**——这两者之间的取舍在 free-threaded 成熟之前不会消失。

### 情况二：单线程程序——没有变快，反而略慢

free-threaded 构建的单线程开销：3.13t 社区实测约慢 35–40%，3.14t 官方口径约 5–10%（视平台与编译器而定）。常规构建不受影响。**单线程代码从去 GIL 中得不到任何好处。**

### 情况三：网络 I/O 密集（Agent / LLM 工程几乎全是这类）——基本没变化

等 HTTP 响应、等模型吐 token 的程序，瓶颈在**远端服务返回多快**，不在本地锁。线程等 I/O 时本来就放下了 GIL，asyncio 更是全程单线程（见 §5），这类负载在哪个构建上表现都一样。

### `asyncio.to_thread` 还用不用？——用，而且它和 GIL 没关系

`to_thread` 解决的问题是**事件循环里必须调用会阻塞的代码**：同步 SDK（老版 redis 客户端）、同步文件 I/O、`time.sleep`、密码哈希。asyncio 是单线程协作式调度，**任何一个阻塞调用都会把整个事件循环卡死**——这件事在有无 GIL 的世界里一模一样：

```python
import asyncio
import time


def blocking_call(seconds: float) -> str:
    time.sleep(seconds)          # 同步阻塞：直接在协程里调它，整个事件循环会定格
    return "同步任务完成"


async def ticker():
    for i in range(4):
        print(f"事件循环跳动 {i}（没被卡住）")
        await asyncio.sleep(0.2)


async def main():
    result, _ = await asyncio.gather(
        asyncio.to_thread(blocking_call, 0.8),  # 阻塞调用扔给后台线程
        asyncio.create_task(ticker()),          # ticker 证明主循环活着
    )
    print(result)


asyncio.run(main())
```

唯一的变化是：在 free-threaded 构建上，用 `to_thread` 跑**纯 Python 的 CPU 密集**函数能真正吃到多核了；在带 GIL 的构建上，它只保证「不卡住事件循环」，不保证「计算变快」。

---

## 5. 现代 Python 工程的调度技术全景

### 5.1 选型总表（2025 年的实际主流）

| 技术 | 真身 | 适用场景 | 备注 |
| --- | --- | --- | --- |
| `asyncio`（FastAPI / uvicorn / httpx） | 单线程事件循环 + 协程 | 网络 I/O 并发的绝对主力：Web 服务、Agent、LLM 应用 | 3.11+ 用 `TaskGroup` / `asyncio.timeout`；细节见 `asyncio.md` |
| `threading` + `ThreadPoolExecutor` | 真操作系统线程 | 阻塞 SDK 桥接（`to_thread`）、I/O 并发、free-threaded 构建上的 CPU 并行 | I/O 等待时释放 GIL，所以 GIL 时代就有效 |
| `asyncio.to_thread()` | 线程池的异步门面 | 事件循环内调用阻塞代码 | 底层是 `loop.run_in_executor` |
| `ProcessPoolExecutor` / `multiprocessing` | 独立进程 | 常规构建上的 CPU 密集计算 | 3.14 起 Linux 等 Unix 系统默认启动方式从 fork 改为 forkserver（一个专职的「孵化进程」，避免 fork 与多线程混用引发状态错乱）；Windows 一直是 spawn，macOS 自 3.8 起也是 |
| `concurrent.interpreters`（3.14，PEP 734） | 一进程多解释器 | 进程级隔离但不想付进程启动成本 | 很新，实际采用少；配套 `InterpreterPoolExecutor` |
| Celery / RQ / arq；Ray / Dask / Joblib | 跨进程 / 跨机 | 后台任务队列、分布式计算 | 解决「单机之外」的问题，与 GIL 无关 |

### 5.2 「Python 还是单线程吗？」——从来就不是，但事件循环是

两个经常被混为一谈的事实：

* **Python 语言从来不是单线程的**：`threading` 创建的是货真价实的操作系统线程，GIL 只是限制它们不能同时执行字节码（I/O 等待和 C 扩展重计算时还会放开）；
* **asyncio 的事件循环从来是单线程的**：协程是「在同一条线程上互相礼让」的函数，不是线程。这一点从过去到现在没有任何变化，去不去 GIL 都不影响它。

真正变了的事实只有一个：**在 free-threaded 构建上，同一进程内的多个线程可以同时执行字节码了**。随之而来的是 §3.3 的要求——共享数据必须显式加锁，与 Java / Go / C++ 等语言看齐。

### 5.3 一个朴素的选择顺序

1. 默认问自己：这是**等别人**（网络 / 磁盘 / 用户）还是**算东西**？
2. 等别人 → `asyncio`（服务端）或线程池（脚本、阻塞 SDK 太多时）；
3. 算东西 → 常规构建用进程池；free-threaded 构建上才考虑直接用线程；
4. 要跨机器、要削峰、要失败重试 → 上任务队列（Celery / arq / RQ），这从来不是 GIL 能替你解决的问题。

---

## 6. 回到本项目

* **版本事实**：`pyproject.toml` 锁定 Python 3.12（本机 3.12.10）。3.12 没有 free-threaded 构建，**GIL 一定存在**，本文 §1 的自查 demo 输出 `None` 印证了这一点。
* **习题映射**（当前构建下的正确预期）：
  * 练习 05（线程池批处理）：练的是 `ThreadPoolExecutor` 的提交、并发上限与异常时正确关闭；注意题面任务（`number * 2`）是**纯 CPU** 的，带 GIL 时多线程不会让它变快——线程池在这里是**资源治理工具**，不是加速器（想提速见 §4 的进程池）；
  * 练习 07（`gather`）、练习 08（`asyncio.Queue` 流水线）：单线程事件循环内的并发，与 GIL 无关；
  * 练习 13 / 51（后台任务登记表）：`Task` 终态管理，同上；
  * 练习 43（租约 + fencing token）：并发正确性 = `threading.Lock` 保护临界区 + fencing token（单调递增的 fencing 编号）拒绝过期写入——锁防「同时改」，token 防「过时写」，两样都不是 GIL 送的；
  * 练习 45（异步基准）：可注入假时钟的串行计时 harness——度量的方法论（时钟、预热、分位数）与 GIL 无关。
* **什么时候才需要考虑 free-threaded**：依赖清单全部适配（带 `t` 标签的 wheel）、负载是纯 Python CPU 密集、且 3.14t 的运行时表现验证过关——三条同时满足才有意义。Agent / LLM 服务是 I/O 密集型，现阶段没有切换的必要。哪天想拿某道 CPU 密集题在 3.14t 上对比加速比，是一个很好的练习。

---

## 附：一页速记

| 问题 | 答案 |
| --- | --- |
| GIL 去掉了吗？ | 没有。3.14 起多了一种官方支持的 free-threaded 构建，默认构建仍带 GIL |
| 怎么判断我的构建？ | `sysconfig.get_config_var("Py_GIL_DISABLED")`：`1` 为 free-threaded，`None` 为常规 |
| GIL 保证我的数据安全吗？ | 从来不保证。它只保证单条字节码原子；复合逻辑（读-改-写）必须自己加锁 |
| 去 GIL 后解释器怎么自保？ | 永生对象 + 偏置/延迟引用计数 + 对象自带小锁 + stop-the-world 审计 + mimalloc |
| 去 GIL 后我的并发问题怎么解决？ | 没有新魔法：`threading.Lock` / `queue.Queue`，协程世界用 `asyncio.Lock` / `asyncio.Queue` |
| 效率变高了吗？ | 仅「free-threaded 构建 + 多线程 + 纯 Python CPU 密集」这一种组合质变；单线程约慢 5–10%；I/O 密集无变化 |
| `to_thread` 过时了吗？ | 没有。阻塞调用会卡死事件循环，这件事与 GIL 无关 |
| 现在跑 CPU 密集用什么？ | 常规构建：进程池。free-threaded 构建：线程也可以 |
| Python 是单线程语言吗？ | 从来不是；asyncio 事件循环从来是单线程；两者不矛盾 |

**速记清单**：

1. 先查构建再谈 GIL：`Py_GIL_DISABLED` 是唯一可靠信号，别凭版本号猜。
2. 把「GIL 保护我」从脑子里删掉：`counter += 1` 是四条字节码，复合逻辑必须加锁——带 GIL 的 3.12 上丢约四分之三更新的实验就是证据。
3. 竞态 demo 里「测试没丢数据」不等于「代码正确」：朴素 `+=` 在常规构建上碰巧不丢，只是切换点恰好没落在中间。
4. free-threaded 构建的内部机制（永生对象 / 偏置与延迟计数 / 对象自带小锁 / stop-the-world）只保解释器自己，不保你的业务数据。
5. 加锁的最小改法：`with lock:` 罩住整段「读-改-写」，锁的粒度 = 逻辑的原子单位。
6. I/O 并发用 asyncio 或线程，CPU 并发用进程池（常规构建）；跨机器用任务队列。
7. `to_thread` 的存在意义是「别让阻塞调用卡死事件循环」，与有没有 GIL 无关。
8. asyncio 是单线程协作式调度，这一点过去、现在、可见的将来都不变。
