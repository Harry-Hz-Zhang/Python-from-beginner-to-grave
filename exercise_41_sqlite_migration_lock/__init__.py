"""题目 41：SQLite 事务与最小版本迁移器。

主线只有一个：练习 ``sqlite3`` 的参数绑定、事务边界和幂等版本表。
不要求并发锁、ORM 或 Web 框架；先把“要么全部成功、要么全部回滚”写对。

【必须定义】请新建 ``solution.py`` 和 ``test_solution.py``，实现：

```python
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Sequence

class MigrationError(RuntimeError): ...
class MigrationDriftError(MigrationError): ...

@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    name: str
    statements: tuple[str, ...]

class MigrationStore:
    def __init__(self, path: str | Path) -> None: ...
    def current_version(self) -> int: ...
    def apply(self, migrations: Sequence[Migration]) -> list[int]: ...
```

要求：版本必须从 1 开始严格递增；名称和 ``statements`` 不能为空，输入顺序错误
抛 ``ValueError``，不能偷偷排序。元数据表 ``_migrations(version primary key,
name, checksum)`` 在同一个事务中创建和写入。校验和使用 ``hashlib.sha256`` 计算
所有 SQL 的 UTF-8 字节。已应用版本只核对名称和校验和，不重复执行；漂移抛
``MigrationDriftError``。新版本必须紧接当前版本；所有新版本共用一次事务，任一
SQL 失败后业务表和元数据都不能留下半成品。空库 ``current_version`` 返回 0。

【必须掌握】``with sqlite3.connect(...)``、``BEGIN``、``commit/rollback``、参数化
SQL（``execute("... VALUES (?)", (value,))``）、主键约束、``Path``、冻结数据类和
异常继承。至少测试首次/重复迁移、乱序/跳号/空字段、回滚、名称漂移、SQL 漂移、
【验收】至少测试首次/重复迁移、乱序/跳号/空字段、回滚、名称漂移、SQL 漂移、UTF-8 和参数绑定。
"""

__all__: list[str] = []

# 进阶验收：增加 process-level 锁、迁移 dry-run、checksum 报告和并发 apply 的 BusyError 重试。

# 外部库边界：本题只用标准库 ``sqlite3``。项目虽然声明了 ``aiosqlite``，但这里不需要
# 异步驱动；若以后要在 async 函数中访问 SQLite，可用 ``async with aiosqlite.connect(path)``，
# 再 ``await connection.execute(...)`` 和 ``await connection.commit()``，但事务/迁移规则不变。
