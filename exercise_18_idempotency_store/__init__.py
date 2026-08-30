"""题目 18：用 set 防止同一个任务重复执行。

幂等的最小形式就是“见过的 key 不再执行”。本题只练集合和条件判断，不加入异步锁、哈希、TTL 或 HTTP 中间件。

【必须定义】
``run_once(key: str, seen: set[str], action: Callable[[], str]) -> tuple[str | None, bool]``：
首次遇到 key 时执行 action、把 key 加入 seen，并返回 ``(结果, True)``；再次遇到时不执行 action，返回 ``(None, False)``。
空 key 抛 ``ValueError``。
``run_once_many(keys: list[str], seen: set[str], action: Callable[[str], str]) -> list[str]``：按顺序执行首次出现的 key，跳过重复项。

【必须掌握】``set``、``in``、可调用对象、返回元组和副作用顺序。

【进阶扩展】新增线程安全的 ``IdempotencyStore``：
3. ``execute(key, action) -> tuple[str | None, bool]``：使用 ``threading.Lock`` 保证检查与写入原子；成功结果缓存，
   重复调用直接返回缓存值；action 异常不写入结果但记录失败次数。
4. ``clear(key=None)`` 支持清除单个或全部缓存；``stats()`` 返回 calls/hits/failures 快照。

【必须掌握】锁临界区、结果缓存、异常后状态和统计快照；不要在锁内执行耗时 action（可用 in-flight 标记讨论改进）。

【验收】除基础场景外，增加并发重复调用、结果副本、异常重试、清理、统计和空 key。至少 14 个断言。
"""

__all__: list[str] = []
