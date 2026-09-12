"""题目 01 参考答案：使用 dataclass + Enum 实现库存。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum


class MaterialStatus(StrEnum):
    """素材允许的生命周期状态。"""

    DRAFT = "DRAFT"
    READY = "READY"
    ARCHIVED = "ARCHIVED"


@dataclass(frozen=True)
class Material:
    """不可变素材对象；状态变更通过 Inventory.change_status 产生新对象。"""

    material_id: str
    advertiser_id: str
    material_type: str
    status: MaterialStatus = MaterialStatus.DRAFT
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """在对象创建边界统一校验必填字符串。"""
        for name, value in (
            ("material_id", self.material_id),
            ("advertiser_id", self.advertiser_id),
            ("material_type", self.material_type),
        ):
            if not value.strip():
                raise ValueError(f"{name} cannot be blank")


class Inventory:
    """按素材 id 索引素材，并对外返回副本/快照。"""

    def __init__(self) -> None:
        """初始化空库存。"""
        self._items: dict[str, Material] = {}

    def add(self, material: Material) -> None:
        """添加素材，重复 id 直接拒绝。"""
        if material.material_id in self._items:
            raise ValueError(f"duplicate material id: {material.material_id}")
        self._items[material.material_id] = material

    def remove(self, material_id: str) -> Material:
        """删除并返回素材；不存在时让 KeyError 保留键名。"""
        return self._items.pop(material_id)

    def get(self, material_id: str) -> Material | None:
        """按 id 查询素材。"""
        return self._items.get(material_id)

    def list_by_advertiser(self, advertiser_id: str) -> list[Material]:
        """按插入顺序返回指定广告主的列表副本。"""
        return [item for item in self._items.values() if item.advertiser_id == advertiser_id]

    def change_status(self, material_id: str, status: MaterialStatus) -> Material:
        """创建新状态对象并替换旧值，避免直接修改 frozen dataclass。"""
        current = self._items[material_id]
        updated = Material(current.material_id, current.advertiser_id, current.material_type, status, current.tags)
        self._items[material_id] = updated
        return updated

    def summary(self) -> dict[MaterialStatus, int]:
        """统计状态数量并返回全新字典。"""
        result = {status: 0 for status in MaterialStatus}
        for item in self._items.values():
            result[item.status] += 1
        return result

    @classmethod
    def from_dicts(cls, rows: Iterable[Mapping[str, object]]) -> Inventory:
        """从字典批量构造；失败时附加行号并丢弃整个批次。"""
        inventory = cls()
        for index, row in enumerate(rows, start=1):
            try:
                status = row.get("status", MaterialStatus.DRAFT)
                if not isinstance(status, MaterialStatus):
                    status = MaterialStatus(str(status))
                tags_value = row.get("tags", ())
                tags = tuple(str(tag) for tag in tags_value) if isinstance(tags_value, (list, tuple)) else ()
                inventory.add(
                    Material(
                        str(row["material_id"]),
                        str(row["advertiser_id"]),
                        str(row["material_type"]),
                        status,
                        tags,
                    )
                )
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f"row {index}: {error}") from error
        return inventory

