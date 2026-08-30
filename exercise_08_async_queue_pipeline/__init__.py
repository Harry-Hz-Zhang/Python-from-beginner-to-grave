"""题目 08：用 asyncio.Queue 传递一批消息。

本题只练一个生产者和一个消费者如何使用 ``asyncio.Queue`` 传递消息，
不做 backpressure、sentinel 设计或多任务编排。

【必须定义】
``async collect(items: Iterable[str]) -> list[str]``：把 items 放入队列，再由消费者按顺序取出，
返回收集结果；输入顺序必须保持不变。
``async collect_batches(items: Iterable[str], batch_size: int = 2) -> list[list[str]]``：每次从队列取出
至多 batch_size 条，返回批次列表；batch_size 小于 1 抛 ``ValueError``。

建议先把所有输入逐个 ``put``，再逐个 ``get``；每次处理结束调用 ``task_done``，最后用 ``join``
确认队列中的工作已经全部完成。本题不要求同时启动多个 task。

【必须掌握】``asyncio.Queue``、``put``、``get``、``task_done``、``await``。

【进阶扩展】新增经典 worker-pool 模板：
3. ``async process_queue(items, handler, workers=2) -> list[str]``：生产者把字符串放入有界队列，启动多个消费者，
   结果按输入序号排序；单项异常取消剩余任务并向外传播。
4. 使用 sentinel 结束消费者，``finally`` 中保证 ``task_done/join`` 和任务回收；workers、队列大小必须校验。

【必须掌握】有界 ``Queue(maxsize=...)``、sentinel、``create_task``、取消传播和 ``gather``。

【验收】除基础场景外，增加多个消费者、背压、异常取消、顺序恢复、空输入和非法参数。至少 12 个断言。
"""

__all__: list[str] = []
