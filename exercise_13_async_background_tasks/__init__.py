"""题目 13：创建并等待一个后台协程。

长任务通常不能阻塞当前函数。本题只练 ``asyncio.create_task``：创建任务、等待任务完成并返回结果，
不加入任务表、轮询接口、取消策略或 FastAPI 生命周期。

【必须定义】
``async run_in_background(work: Awaitable[str]) -> str``：用 ``asyncio.create_task`` 启动 work，
等待并返回结果；work 抛出的异常必须继续向外传播。
``async run_many(works: list[Awaitable[str]]) -> list[str]``：为每个 work 创建 task，并按输入顺序收集结果。

建议测试时定义一个只执行 ``await asyncio.sleep(0)`` 后返回字符串的 fake 协程；不要启动线程或 Web 服务。

【必须掌握】``async def``、``Awaitable``、``create_task``、``await task`` 和异常传播。

【进阶扩展】新增 ``class BackgroundRegistry``：
3. ``start(name, work) -> asyncio.Task[str]``：同名任务拒绝覆盖，任务完成后可通过 ``result(name)`` 读取并自动从活动表移除。
4. ``cancel_all()``：取消并等待所有活动任务，保留 ``CancelledError`` 语义；``run_many`` 复用该清理逻辑。

【必须掌握】任务生命周期表、done callback、取消和 ``asyncio.gather(return_exceptions=...)`` 的取舍。

【验收】除基础场景外，增加同名冲突、结果读取、任务异常、批量取消、无活动任务和资源清理。至少 12 个断言。
"""

__all__: list[str] = []
