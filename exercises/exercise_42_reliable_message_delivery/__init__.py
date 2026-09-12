"""题目 42：内存 Transactional Outbox 与一次重试。

主线是“业务写入成功后，消息不能丢”：先放入 outbox，再由 worker 发布。本题不做
租约、并发 worker 或消息中间件，只练状态转换、幂等键和指数退避。

【必须定义】请新建 ``solution.py`` 和 ``test_solution.py``，实现 ``DeliveryStatus``（PENDING、
SENT、DEAD）、冻结 ``OutboxMessage(message_id, topic, payload, attempts=0,
available_at=0.0, status=PENDING, last_error=None)``、``OutboxStore`` 的
``add``、``pending(now, limit=100)``、``mark_sent``、``mark_failed``，以及
``DeliveryWorker(store, publisher: Callable[[str, str, dict[str, object]], Awaitable[None]], *, clock)``
和 ``async run_once(limit=100)``。

要求：``message_id`` 去重且复制 payload；``pending`` 只返回到期的 PENDING 消息，
按插入顺序截断；成功标记 SENT，失败增加 attempts，并按
``base_delay * 2 ** (attempts - 1)`` 设置下次时间，达到上限进入 DEAD。worker 必须
把 ``message_id`` 传给 publisher，单条失败不影响后续消息；``CancelledError`` 原样
传播。错误文本最多保留 256 个字符。

【必须掌握】``StrEnum``、``dataclass``、``replace``、防御性复制、``async/await``、
异常分支和指数退避。【验收】至少测试去重、成功、失败重试、DEAD、顺序、limit、取消和
payload 不被调用方修改。
"""

__all__: list[str] = []

# 进阶验收：增加租约式 claim、幂等 publisher、死信导出和可注入退避策略；取消必须释放 claim。
