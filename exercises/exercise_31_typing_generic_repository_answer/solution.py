"""题目 31 参考答案：Python 3.12+ 泛型列表仓库。"""


class Repository[T]:
    """使用 PEP 695 新语法声明的泛型仓库。"""

    def __init__(self) -> None:
        self._items: list[T] = []

    def add(self, item: T) -> None:
        """追加一个 T 类型的元素。"""

        self._items.append(item)

    def all(self) -> list[T]:
        """返回内部列表的副本。"""

        return list(self._items)

    def first(self) -> T | None:
        """返回第一个元素；仓库为空时返回 None。"""

        return self._items[0] if self._items else None

    def remove(self, item: T) -> bool:
        """删除第一个相等元素，返回是否找到。"""

        try:
            self._items.remove(item)
        except ValueError:
            return False
        return True

    def snapshot(self) -> tuple[T, ...]:
        """返回不可变快照，适合并发读或日志记录。"""

        return tuple(self._items)

    def filter(self, predicate) -> list[T]:  # type: ignore[no-untyped-def]
        """按谓词筛选并返回新列表。"""

        return [item for item in self._items if predicate(item)]

    def count(self) -> int:
        return len(self._items)

    def get(self, item_id: object) -> T | None:
        """按对象的 id 属性查找；普通值没有 id 时返回 None。"""

        return next((item for item in self._items if getattr(item, "id", None) == item_id), None)

    def upsert(self, item: T) -> None:
        """按 id 替换已有对象，否则追加。"""

        item_id = getattr(item, "id", None)
        for index, current in enumerate(self._items):
            if item_id is not None and getattr(current, "id", None) == item_id:
                self._items[index] = item
                return
        self._items.append(item)


if __name__ == "__main__":
    numbers = Repository[int]()
    assert numbers.first() is None
    numbers.add(1)
    numbers.add(2)
    snapshot = numbers.all()
    snapshot.append(3)
    assert numbers.all() == [1, 2]
    assert numbers.remove(1) and not numbers.remove(9)
