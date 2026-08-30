"""题目 19：使用 logging 输出一条结构化事件。

观测先从清晰日志开始。本题只练标准库 ``logging`` 的 logger、级别和消息格式，不做 ContextVar、
Prometheus 或 ASGI middleware。

【必须定义】
``log_event(logger: logging.Logger, event: str, **fields: object) -> None``：使用 ``logger.info`` 输出
``event=<event> key=value`` 形式的一条消息，字段按传入顺序追加；值统一使用 ``str``，不输出 secret 字段。
``format_event(event: str, **fields: object) -> str``：返回同样的安全文本但不写日志，便于单元测试。

【必须掌握】``logging.getLogger``、``logger.info``、关键字参数、字符串拼接和敏感字段过滤。

【进阶扩展】补齐最小可观测上下文：
3. 使用 ``contextvars.ContextVar`` 实现 ``bind_context(request_id, trace_id=None)``、``clear_context()``；
   ``format_event`` 自动附加已绑定字段，显式字段优先且仍要过滤 token/secret/password。
4. ``class EventMetrics``：按 event 计数、``observe_latency`` 记录样本，并提供不可变 ``snapshot()``。

【必须掌握】ContextVar 请求隔离、结构化字段优先级、计数器和测试中的上下文清理。

【验收】除基础场景外，增加上下文覆盖、嵌套/清理、password 过滤、指标快照副本和中文字段。至少 14 个断言。
"""

__all__: list[str] = []
