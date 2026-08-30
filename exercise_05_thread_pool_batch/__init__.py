"""题目 05：用线程池并行执行独立任务。

假设每个 Agent 子任务彼此独立。本题只练 ``concurrent.futures.ThreadPoolExecutor`` 的基本用法，
不处理锁、重试、取消或自定义调度器。

【必须定义】
``parallel_double(numbers: Iterable[int], workers: int = 2) -> list[int]``：在线程池中对每个数字
计算 ``number * 2``，按输入顺序返回结果；``workers`` 小于 1 时抛 ``ValueError``。
``parallel_apply[T, R](items: Iterable[T], worker: Callable[[T], R], workers: int = 2) -> list[R]``：
   把通用 worker 应用于每个输入，保持输入顺序；worker 的异常直接传播。

【必须掌握】``ThreadPoolExecutor``、``executor.map``、``Callable``、Python 3.12+ 函数类型参数和参数校验。

【进阶扩展】保留 ``parallel_apply`` 作为主入口，并新增：
3. ``parallel_apply_retry(items, worker, workers=2, retries=1)``：单项失败时只重试该项，最终仍失败才向外抛出；结果顺序不变。
4. ``parallel_sum(numbers, workers=2) -> int``：复用并行计算后求和，空输入返回 0。
重试次数不能为负，线程池必须在异常和取消时正确关闭。

【必须掌握】``submit/map``、``Future``、重试边界、上下文管理器和可调用对象的泛型签名。

【验收】除基础场景外，增加每项独立重试、失败项不影响其他项、顺序保持、取消清理和求和。
至少 12 个断言。
"""

__all__: list[str] = []
