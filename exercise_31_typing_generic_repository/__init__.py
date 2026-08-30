"""题目 31：给一个简单仓库加上泛型。

泛型的价值是让同一个容器可以保存不同类型。本题使用 Python 3.12+ 的 PEP 695 新语法，
不再手动导入 ``TypeVar`` 和 ``Generic``；不做 Protocol、TypedDict、overload 或数据库 Repository。

【必须定义】
``class Repository[T]``：提供 ``add(item: T) -> None``、``all() -> list[T]`` 和
``first() -> T | None``。``all`` 返回新列表，调用方修改结果不能影响仓库。

【必须掌握】``class Repository[T]``、类型参数 ``T``、实例属性、列表副本和 ``None``。

【验收】空仓库、添加字符串/整数、顺序、first 和结果副本。至少 6 个断言。

【进阶扩展】新增 ``Protocol Identifiable`` 与 ``get(id)``、``upsert``、``filter``；仓库支持快照迭代器和只读统计，
并用 ``overload`` 为 predicate 提供类型提示。禁止暴露内部列表。

建议先把 T 当作“占位类型”理解，再用一个带 id 的 dataclass 验证泛型仓库的类型边界。
"""

__all__: list[str] = []
