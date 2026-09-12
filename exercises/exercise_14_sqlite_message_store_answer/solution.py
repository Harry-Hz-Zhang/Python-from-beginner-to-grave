"""题目 14 参考答案：sqlite3 消息表与事务批处理。"""

import sqlite3


def create_table(connection: sqlite3.Connection) -> None:
    """创建消息表，重复调用安全。"""

    connection.execute(
        "CREATE TABLE IF NOT EXISTS messages "
        "(id INTEGER PRIMARY KEY, content TEXT NOT NULL)"
    )
    connection.commit()


def add_message(connection: sqlite3.Connection, content: str) -> int:
    """插入非空消息并返回 id。"""

    if not content.strip():
        raise ValueError("content cannot be blank")
    cursor = connection.execute("INSERT INTO messages(content) VALUES (?)", (content,))
    connection.commit()
    return int(cursor.lastrowid)


def list_messages(connection: sqlite3.Connection) -> list[tuple[int, str]]:
    """按插入顺序返回消息。"""

    return list(connection.execute("SELECT id, content FROM messages ORDER BY id"))


def get_message(connection: sqlite3.Connection, message_id: int) -> tuple[int, str] | None:
    """按主键读取一条消息，不存在时返回 None。"""

    row = connection.execute(
        "SELECT id, content FROM messages WHERE id = ?", (message_id,)
    ).fetchone()
    return None if row is None else (int(row[0]), str(row[1]))


def add_messages(connection: sqlite3.Connection, contents: list[str]) -> list[int]:
    """在一个事务中批量插入；任一非法内容全部回滚。"""

    if any(not content.strip() for content in contents):
        raise ValueError("content cannot be blank")
    try:
        with connection:
            ids: list[int] = []
            for content in contents:
                cursor = connection.execute("INSERT INTO messages(content) VALUES (?)", (content,))
                ids.append(int(cursor.lastrowid))
            return ids
    except Exception:
        connection.rollback()
        raise


def search_messages(connection: sqlite3.Connection, keyword: str, limit: int = 20) -> list[tuple[int, str]]:
    """按参数化 LIKE 查询消息。"""

    if limit < 1:
        raise ValueError("limit must be positive")
    pattern = f"%{keyword}%"
    return list(connection.execute("SELECT id, content FROM messages WHERE content LIKE ? ORDER BY id LIMIT ?", (pattern, limit)))


def delete_message(connection: sqlite3.Connection, message_id: int) -> bool:
    """删除消息并返回是否确实存在。"""

    cursor = connection.execute("DELETE FROM messages WHERE id = ?", (message_id,))
    connection.commit()
    return cursor.rowcount == 1


if __name__ == "__main__":
    connection = sqlite3.connect(":memory:")
    create_table(connection)
    first = add_message(connection, "hello")
    assert get_message(connection, first) == (first, "hello")
    assert get_message(connection, 999) is None
    assert list_messages(connection) == [(first, "hello")]
    second = add_messages(connection, ["中文", "world"])
    assert search_messages(connection, "中") == [(second[0], "中文")]
    assert delete_message(connection, first) and not delete_message(connection, first)
