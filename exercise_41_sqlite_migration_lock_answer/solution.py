"""题目 41 参考答案：一个连接、一个事务、一个版本表。"""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


class MigrationError(RuntimeError):
    """迁移执行失败。"""


class MigrationDriftError(MigrationError):
    """已应用版本的名称或 SQL 校验和发生变化。"""


@dataclass(frozen=True, slots=True)
class Migration:
    """一个数据库版本及其 SQL。"""

    version: int
    name: str
    statements: tuple[str, ...]


def _checksum(migration: Migration) -> str:
    return hashlib.sha256("\n".join(migration.statements).encode("utf-8")).hexdigest()


class MigrationStore:
    """用 SQLite 原生事务保证迁移原子性和重复执行幂等。"""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def current_version(self) -> int:
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS _migrations (version INTEGER PRIMARY KEY, name TEXT NOT NULL, checksum TEXT NOT NULL)"
            )
            row = connection.execute("SELECT COALESCE(MAX(version), 0) FROM _migrations").fetchone()
            return int(row[0])

    @staticmethod
    def _validate(migrations: Sequence[Migration]) -> None:
        previous = 0
        for migration in migrations:
            if migration.version != previous + 1 or not migration.name.strip() or not migration.statements:
                raise ValueError("migrations must be contiguous from version 1 with non-empty name and SQL")
            if any(not isinstance(statement, str) or not statement.strip() for statement in migration.statements):
                raise ValueError("migration SQL statements must be non-empty strings")
            previous = migration.version

    def apply(self, migrations: Sequence[Migration]) -> list[int]:
        """校验并在一个事务中执行尚未应用的版本。"""
        self._validate(migrations)
        added: list[int] = []
        try:
            with self._connect() as connection:
                connection.execute("BEGIN")
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS _migrations (version INTEGER PRIMARY KEY, name TEXT NOT NULL, checksum TEXT NOT NULL)"
                )
                existing = {
                    int(version): (str(name), str(checksum))
                    for version, name, checksum in connection.execute(
                        "SELECT version, name, checksum FROM _migrations ORDER BY version"
                    )
                }
                current = max(existing, default=0)
                for migration in migrations:
                    checksum = _checksum(migration)
                    if migration.version in existing:
                        if existing[migration.version] != (migration.name, checksum):
                            raise MigrationDriftError(f"migration {migration.version} drifted")
                        continue
                    if migration.version != current + 1:
                        raise MigrationError(f"expected version {current + 1}, got {migration.version}")
                    for statement in migration.statements:
                        connection.execute(statement)
                    connection.execute(
                        "INSERT INTO _migrations(version, name, checksum) VALUES (?, ?, ?)",
                        (migration.version, migration.name, checksum),
                    )
                    added.append(migration.version)
                    current = migration.version
                connection.commit()
        except (MigrationError, ValueError):
            raise
        except sqlite3.Error as error:
            raise MigrationError(f"migration failed: {error}") from error
        return list(added)

    @staticmethod
    def dry_run(migrations: Sequence[Migration]) -> tuple[int, ...]:
        """只校验并返回待执行版本，不触碰数据库。"""

        MigrationStore._validate(migrations)
        return tuple(migration.version for migration in migrations)


def demo() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        store = MigrationStore(Path(directory) / "a.db")
        migrations = [Migration(1, "users", ("CREATE TABLE users(id INTEGER PRIMARY KEY)",))]
        assert store.apply(migrations) == [1]
        assert store.apply(migrations) == []


if __name__ == "__main__":
    demo()
