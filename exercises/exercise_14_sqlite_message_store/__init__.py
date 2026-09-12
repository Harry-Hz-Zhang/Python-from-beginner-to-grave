"""题目 14：用 sqlite3 保存一张简单消息表。

数据库先从标准库开始。本题只练连接、建表、插入和查询，不使用 SQLAlchemy、异步 session 或 ORM。
使用 ``sqlite3.Connection``，测试采用临时内存数据库。

【必须定义】
1. ``create_table(connection) -> None``：创建 ``messages(id INTEGER PRIMARY KEY, content TEXT NOT NULL)``，
   重复调用安全。
2. ``add_message(connection, content: str) -> int``：插入消息并返回自增 id，空白内容抛 ``ValueError``。
3. ``list_messages(connection) -> list[tuple[int, str]]``：按 id 升序返回全部消息。
4. ``get_message(connection, message_id: int) -> tuple[int, str] | None``：按主键读取，不存在返回 None。

【必须掌握】``sqlite3.connect``、参数化 SQL、``commit``、``cursor`` 和查询结果。

【进阶扩展】把单条操作提升为可复用的事务模板：
5. ``add_messages(connection, contents) -> list[int]``：在一个事务中批量插入，任一空白内容时全部回滚。
6. ``search_messages(connection, keyword, limit=20)``：参数化 ``LIKE`` 查询，按 id 排序并限制返回条数。
7. ``delete_message(connection, message_id) -> bool``：删除并返回是否存在；SQL 必须参数绑定。

【必须掌握】``with connection`` 事务边界、批量参数、``LIKE`` 参数化和回滚验证。

【验收】除基础场景外，增加批量原子性、搜索转义、删除幂等、SQL 注入字符串和事务失败后的连接可继续使用。
至少 14 个断言。
"""

__all__: list[str] = []

# 外部库边界：本题故意只使用标准库 sqlite3，
# 不需要导入 SQLAlchemy，也不需要安装/启动数据库服务。
#
# 将来升级为异步 ORM 时，最常见的 SQLAlchemy 入口是：
# ``create_async_engine(url)`` 创建引擎，``async_sessionmaker(engine)`` 创建会话工厂，
# ``DeclarativeBase + Mapped[T] + mapped_column`` 定义模型，``select(Model)`` 构造查询，
# ``async with Session.begin()`` 自动提交或回滚。先掌握本题的参数化 SQL 和事务，再引入 ORM。
