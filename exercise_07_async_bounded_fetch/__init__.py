"""题目 07：使用 asyncio.gather 等待多个异步结果。

多个 Agent 工具调用常常可以同时等待。本题只练协程、``asyncio.gather`` 和列表结果，
不加入信号量、超时或取消处理。

【必须定义】
``async fetch_all(fetch, ids: Iterable[str]) -> list[str]``：对每个 id 调用异步函数
``await fetch(id)``，并按输入顺序返回结果。
``async fetch_dict(fetch, ids: Iterable[str]) -> dict[str, str]``：复用 fetch_all 的结果，按 id 组成字典；
重复 id 时后一个结果覆盖前一个。

建议先用列表推导式生成多个协程对象，再把它们展开传给 ``asyncio.gather``。测试里的 fetch 使用
``asyncio.sleep(0)`` 即可，不需要真实网络。

【必须掌握】``async def``、``await``、``asyncio.gather``、异步函数参数。

【进阶扩展】为真实上游增加两个边界（参数使用关键字以兼容旧调用）：
3. ``fetch_all(..., max_concurrency: int | None = None, timeout: float | None = None)``：可选信号量限制并发，
   可选 ``asyncio.wait_for`` 超时；参数非法抛 ``ValueError``。
4. ``fetch_dict`` 透传上述参数，并在取消时等待/取消已创建任务，不能留下 pending task。

【必须掌握】``asyncio.Semaphore``、``wait_for``、``create_task``、取消传播和 ``gather`` 的异常语义。

【验收】除基础场景外，增加并发上限、单项超时、取消清理、重复 id 和空输入。至少 12 个断言。
"""

__all__: list[str] = []
