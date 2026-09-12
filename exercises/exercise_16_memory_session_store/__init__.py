"""题目 16：用字典保存会话消息。

先理解存储接口，再接 Redis。本题只练字典、列表和分页，不使用 Redis 客户端、TTL 或异步协议。

【必须定义】
``class SessionStore``：
``append(session_id: str, message: str) -> None`` 追加消息；
``load(session_id: str, offset: int = 0, limit: int = 20) -> list[str]`` 按切片返回消息。
offset 不能小于 0，limit 必须大于 0，否则抛 ``ValueError``；未知会话返回空列表。
提供 ``count(session_id) -> int`` 返回消息数量，以及 ``delete(session_id) -> None`` 删除会话；重复删除安全。

【必须掌握】实例属性、``dict.setdefault``、列表切片和参数校验。

【进阶扩展】模拟 Redis 常见的会话边界（仍只用内存）：
3. 构造函数接收可选 ``clock: Callable[[], float]``；新增 ``set_ttl(session_id, seconds)`` 和 ``purge_expired()``，
   过期会话读取为空且自动删除。
4. 新增 ``load_latest(session_id, limit=20)``、``search(session_id, keyword)``，均返回副本；空白 session/message 必须拒绝。

【必须掌握】依赖注入时钟、TTL 状态机、切片副本和惰性清理。

【验收】除基础场景外，增加多个会话 TTL、边界时刻、续期、搜索、最新 N 条、输入校验和调用方修改副本。至少 16 个断言。
"""

__all__: list[str] = []

# ============================================================================
# Redis（redis-py）入门：本题用内存模拟，不连接真实 Redis
# ============================================================================
# 真实客户端通常这样创建（``decode_responses=True`` 让返回值是 str 而不是 bytes）：
#
#     import redis
#     client = redis.Redis.from_url("redis://localhost:6379/0", decode_responses=True)
#     client.set("session:1", "hello", ex=60)  # ex：秒级 TTL
#     client.get("session:1")
#     client.lpush("session:1:messages", "newest")
#     client.lrange("session:1:messages", 0, 19)
#
# - ``Redis.from_url``/``Redis(host, port, db)`` 创建连接池客户端，结束时 close。
# - ``set(name, value, ex=..., nx=...)`` 可设置过期时间或“仅不存在时写入”。
# - ``get/set`` 适合字符串/JSON，``lpush/lrange`` 适合消息列表，``hset/hget`` 适合哈希。
# - Redis 的 TTL、网络异常和原子命令要单独测试；本题的 clock 注入让边界时刻可确定复现。
