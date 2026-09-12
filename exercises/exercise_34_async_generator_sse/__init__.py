"""题目 34：把一个事件编码成 SSE 文本。

Server-Sent Events 的核心只是固定格式。本题只练字符串格式化和异步生成器，不实现心跳、重放或取消管理。

【必须定义】
``async def one_event(event: str, data: str) -> AsyncIterator[str]``：只 yield 一次
``event: <event>\\ndata: <data>\\n\\n``；event 或 data 含换行时抛 ``ValueError``。

【必须掌握】``async def``、``yield``、异步迭代器、换行校验和 f-string。

【验收】普通事件、中文、空字符串、换行拒绝和只产生一次。至少 5 个断言。

【进阶扩展】新增 ``stream_events(values, heartbeat=0)``：在事件之间可选 yield heartbeat，支持 ``id`` 字段和多行 data；
生成器被取消时必须在 finally 中关闭资源，禁止把异常编码成成功事件。

【验收】增加多事件、heartbeat、id、多行 data、取消清理和换行拒绝。至少 12 个断言。
"""

__all__: list[str] = []
