"""题目 01：广告素材库存管理。

你只需要在本目录新建 `solution.py` 和 `test_solution.py`，不要修改本文件。
本题不接数据库、不接网络，目标是把一个小问题写成清晰的 Python 对象。

【必须定义的类型】
1. `MaterialStatus(Enum)`：定义 `DRAFT`、`READY`、`ARCHIVED` 三个字符串枚举值。
2. `Material`：使用 `@dataclass(frozen=True)`，字段必须是：
   `material_id: str`、`advertiser_id: str`、`material_type: str`、
   `status: MaterialStatus = MaterialStatus.DRAFT`、`tags: tuple[str, ...] = ()`。
   在 `__post_init__` 中拒绝空白 id、广告主和素材类型。
3. `Inventory`：内部用 `dict[str, Material]` 保存素材，并定义：
   - `add(self, material: Material) -> None`：重复 id 抛 `ValueError`。
   - `remove(self, material_id: str) -> Material`：不存在抛 `KeyError`。
   - `get(self, material_id: str) -> Material | None`。
   - `list_by_advertiser(self, advertiser_id: str) -> list[Material]`：按插入顺序返回副本。
   - `change_status(self, material_id: str, status: MaterialStatus) -> Material`。
   - `summary(self) -> dict[MaterialStatus, int]`：返回新字典，不能暴露内部状态。
   - `@classmethod from_dicts(cls, rows: Iterable[Mapping[str, object]]) -> Inventory`：
     按行构造，某行失败时抛 `ValueError("row <行号>: ...")`，且不返回半成品库存。

【必须掌握】
```python
from dataclasses import dataclass
from enum import StrEnum
from collections.abc import Iterable, Mapping

@dataclass(frozen=True)
class Material: ...

for item in items:
    ...
return {status: count for status, count in counts.items()}
```

【验收用例】空库存；正常增删改查；重复 id；不存在的 id；无效枚举；批量数据第 2 行损坏；
调用方修改 `summary()` 或列表结果后，库存原数据仍不变。测试至少写 8 个断言。
"""

__all__: list[str] = []

# 外部依赖提醒：本题题面只需要 dataclasses、enum、dict 等标准库。
# 如果看到 solution.py 中的 ``pygments`` 或 ``textual`` 导入，那是额外的练习代码，
# 不在 pyproject.toml 中，也不是本题要求；小白答案可以直接删除这两个未使用导入。
