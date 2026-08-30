"""题目 33：用固定窗口限制调用次数。

限流可以先从最容易读懂的计数开始。本题只练字典计数，不实现 token bucket、单调时钟、锁或异步接口。

【必须定义】
``class RateLimiter``：构造参数 ``limit: int``；``allow(user_id: str) -> bool`` 每次调用把该用户
计数加一，前 limit 次返回 True，之后返回 False；``reset(user_id: str) -> None`` 清零计数。

【必须掌握】类属性、``dict.get``、条件判断和方法调用。

【验收】limit=1/2、多个用户互不影响、超过上限、reset 和非法负数 limit。至少 7 个断言。

【进阶扩展】新增 ``WindowRateLimiter(limit, window, clock)``：按用户记录窗口起点，支持 ``retry_after`` 和 ``remaining``；
边界 ``now == reset_at`` 视为新窗口。保留固定窗口实现作为对照，不引入 Redis。

【验收】增加窗口滚动、边界时刻、不同用户、retry_after、非法时钟和并发锁语义。至少 12 个断言。
"""

__all__: list[str] = []
