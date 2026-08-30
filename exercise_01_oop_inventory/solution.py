from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from collections.abc import Mapping, Iterable

from pygments.styles import material
from textual import keys


class MaterialStatus(Enum):
    DRAFT = 1
    READY = 2
    ARCHIVED = 3

@dataclass(frozen=True)
class Material:
    material_id: str
    advertiser_id: str
    material_type: str
    status: MaterialStatus = MaterialStatus.DRAFT
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name, v in self.__dict__.items():
            if v.strip() == "":
                raise ValueError(f"{name} is empty")
        return None

class Inventory:
    def __init__(self, items: Mapping[str, object] | None = None) -> None:
        self._items: dict[str, Material] = dict(items) if items is not None else {}

    def add(self, material: Material) -> None:
        if material.material_id in self._items:
            raise ValueError(f"Material {material.material_id} already exists")
        self._items[material.material_id] = material

    def remove(self, material: Material) -> None:
        if material.material_id in self._items:
            self._items.pop(material.material_id)
        else:
            raise ValueError(f"Material {material.material_id} does not exist")

    def get(self, id: str) -> Material:
        if id in self._items:
            return self._items[id]
        else:
            raise ValueError(f"Material {id} does not exist")

    def list_by_advertiser(self, advertiser_id: str) -> list[Material]:
        ans = []
        for item in self._items.values():
            if item.advertiser_id == advertiser_id:
                ans.append(item)
        return ans

    def change_status(self, id: str, status: MaterialStatus) -> None | Material:
        if id in self._items:
            self._items[id].status = status
            return self._items[id]
        else:
            raise ValueError(f"Material {id} does not exist")

    def summary(self) -> dict[MaterialStatus, int]:
        result = {status: 0 for status in MaterialStatus}
        for item in self._items.values():
            result[item.status] += 1
        return result

    @classmethod
    def from_dict(cls, rows: Iterable[Mapping[str, object]]) -> None:
        inventory = cls()
        for index,row in enumerate(rows, start=1):
            try:
                status = row.get("status", MaterialStatus.DRAFT)
                if not isinstance(status, MaterialStatus):
                    status = MaterialStatus(status)

                tag_v = row.get("tags")
                tags = (str(tag) for tag in tag_v) if isinstance(tag_v, (list, tuple)) else str()
                inventory.add(Material(
                    material_id=str(row.get("material_id")),
                    advertiser_id=str(row.get("advertiser_id")),
                    material_type=str(row.get("material_type")),
                    status=status,
                    tags=tuple(tags),
                ))

            except (ValueError, TypeError, KeyError) as e:
                raise ValueError(f"{index}. {e}") from e
        return inventory




