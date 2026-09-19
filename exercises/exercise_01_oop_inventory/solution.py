from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum


class MaterialStatus(StrEnum):
    """素材允许的生命周期状态枚举。
    
    使用 Python 3.11+ 的 StrEnum，相比于普通 Enum，其成员既是枚举又是 str 类型，
    在进行 JSON 序列化、字典键比对或与外部数据库/前端交互时具有天然的友好性与类型安全性。
    """

    DRAFT = "DRAFT"        # 草稿：新创建未提交审核
    READY = "READY"        # 就绪：审核通过，可投放入广告管道
    ARCHIVED = "ARCHIVED"  # 已归档：素材生命周期终结，不再参与投放


@dataclass(frozen=True)
class Material:
    """广告素材领域模型（值对象）。
    
    设计关键点说明：
    1. frozen=True：将数据类设为不可变（Immutable）。在 Agent 或高并发流水线中，
       不可变对象天然线程安全，能彻底杜绝隐式的对象属性就地篡改 Bug。
    2. tags 采用不可变元组 tuple[str, ...] 而非可变列表 list[str]，确保对象的内部状态完全不可变。
    """

    material_id: str                                  # 素材全局唯一标识符
    advertiser_id: str                                # 所属广告主账户 ID
    material_type: str                                # 素材业务类型（如 "image", "video", "copywriting"）
    status: MaterialStatus = MaterialStatus.DRAFT     # 当前素材状态，默认为草稿态
    tags: tuple[str, ...] = ()                        # 素材业务标签元组

    def __post_init__(self) -> None:
        """对象初始化后的数据契约校验。
        
        在 dataclass 完成默认的 __init__ 字段赋值后自动触发：
        用于实现领域边界的防御性编程，拒绝任何由纯空白字符（如空格、换行、制表符）构成的无效必填字段。
        """
        for field_name, field_value in (
            ("material_id", self.material_id),
            ("advertiser_id", self.advertiser_id),
            ("material_type", self.material_type),
        ):
            # 校验字符串是否仅包含空白或为空
            if not field_value or not field_value.strip():
                raise ValueError(f"{field_name} cannot be blank")


class Inventory:
    """素材库存仓储类。
    
    负责维护内存中所有素材的索引与状态，提供增删改查及批量构建能力。
    内部以 material_id 为键，Material 对象为值，保障 O(1) 的检索性能。
    """

    def __init__(self) -> None:
        """初始化一个空的素材库存字典。"""
        # 保护性私有属性，外部无法直接访问或随意替换字典内部结构
        self._items: dict[str, Material] = {}

    def add(self, material: Material) -> None:
        """向库存中注册新素材。
        
        若 material_id 已存在则抛出 ValueError，防止数据被意外静默覆盖。
        """
        if material.material_id in self._items:
            raise ValueError(f"duplicate material id: {material.material_id}")
        self._items[material.material_id] = material

    def remove(self, material_id: str) -> Material:
        """从库存中移除指定 ID 的素材并返回被删除的对象。
        
        若素材不存在，直接让底层的 dict.pop 抛出标准 KeyError，保留原始键名以便调用方定位。
        """
        return self._items.pop(material_id)

    def get(self, material_id: str) -> Material | None:
        """根据素材 ID 安全查询素材对象。
        
        如果存在则返回对应 Material 实例，不存在则返回 None，不抛出异常。
        """
        return self._items.get(material_id)

    def list_by_advertiser(self, advertiser_id: str) -> list[Material]:
        """按照插入顺序返回属于指定广告主的所有素材列表副本。
        
        使用列表推导式返回新的列表对象（浅拷贝），防止调用方在外部修改列表结构影响库存内部存储。
        """
        return [item for item in self._items.values() if item.advertiser_id == advertiser_id]

    def change_status(self, material_id: str, status: MaterialStatus) -> Material:
        """变更指定素材的状态。
        
        架构模式（不可变对象状态替换）：
        由于 Material 被标记为 frozen=True，无法直接通过 `material.status = ...` 原地赋值。
        正确且安全的做法是：读取原属性并构造一个包含新状态的全新 Material 实例，
        然后将库存字典中的指针指向新对象。这样即使并发读线程持有旧对象快照也不会产生竞态冲突。
        """
        current = self._items[material_id]  # 若 ID 不存在此处自然抛出 KeyError
        updated = Material(
            material_id=current.material_id,
            advertiser_id=current.advertiser_id,
            material_type=current.material_type,
            status=status,
            tags=current.tags,
        )
        self._items[material_id] = updated
        return updated

    def summary(self) -> dict[MaterialStatus, int]:
        """生成并返回当前库存中各个状态素材数量的统计字典。
        
        通过遍历 MaterialStatus 预初始化所有枚举键为 0，再聚合统计，
        确保返回的是一份全新字典，调用方无论如何修改该返回值都不会污染内部状态。
        """
        result = {s: 0 for s in MaterialStatus}
        for item in self._items.values():
            result[item.status] += 1
        return result

    @classmethod
    def from_dicts(cls, rows: Iterable[Mapping[str, object]]) -> Inventory:
        """工厂方法：从多行原始字典/映射中批量解析并构建 Inventory 实例。
        
        容错与事务性设计：
        - 使用 enumerate(..., start=1) 跟踪行号。
        - 对每一行进行类型转换与防御性校验（如非法状态转换、非结构化标签转换）。
        - 一旦某一行出现 KeyError/TypeError/ValueError，立即抛出包含明确行号的 ValueError，
          实现“全有或全无（All-or-Nothing）”的原子性，避免向调用方暴露未初始化的半成品库存。
        """
        inventory = cls()
        for index, row in enumerate(rows, start=1):
            try:
                # 1. 解析状态：支持传入字符串或已经是枚举对象
                raw_status = row.get("status", MaterialStatus.DRAFT)
                status = raw_status if isinstance(raw_status, MaterialStatus) else MaterialStatus(str(raw_status))

                # 2. 解析标签：将可迭代对象安全收拢为不可变字符串元组
                raw_tags = row.get("tags", ())
                tags = tuple(str(t) for t in raw_tags) if isinstance(raw_tags, (list, tuple)) else ()

                # 3. 构造并加入库存
                inventory.add(
                    Material(
                        material_id=str(row["material_id"]),
                        advertiser_id=str(row["advertiser_id"]),
                        material_type=str(row["material_type"]),
                        status=status,
                        tags=tags,
                    )
                )
            except (KeyError, TypeError, ValueError) as err:
                raise ValueError(f"row {index}: {err}") from err
        return inventory


if __name__ == "__main__":
    # 模块自测断言（契约与边界测试验证）
    # 1. 基础增删改查
    inv = Inventory()
    m1 = Material("m_01", "adv_100", "image", MaterialStatus.DRAFT, ("banner", "summer"))
    inv.add(m1)
    assert inv.get("m_01") == m1
    assert inv.summary()[MaterialStatus.DRAFT] == 1

    # 2. 状态变更验证（不可变替换）
    updated = inv.change_status("m_01", MaterialStatus.READY)
    assert updated.status == MaterialStatus.READY
    assert inv.get("m_01") is not None and inv.get("m_01").status == MaterialStatus.READY
    assert inv.summary()[MaterialStatus.READY] == 1
    assert inv.summary()[MaterialStatus.DRAFT] == 0

    # 3. 重复 ID 防御
    try:
        inv.add(Material("m_01", "adv_100", "image"))
        raise AssertionError("Should raise ValueError for duplicate id")
    except ValueError:
        pass

    # 4. 空白字段防御
    try:
        Material("   ", "adv_100", "image")
        raise AssertionError("Should raise ValueError for blank id")
    except ValueError:
        pass

    # 5. 删除素材与 KeyError 验证
    removed = inv.remove("m_01")
    assert removed.material_id == "m_01"
    assert inv.get("m_01") is None

    # 6. 批量构建与行号异常断言
    raw_data = [
        {"material_id": "m_10", "advertiser_id": "adv_01", "material_type": "video"},
        {"material_id": "  ", "advertiser_id": "adv_01", "material_type": "video"},  # 第 2 行损坏
    ]
    try:
        Inventory.from_dicts(raw_data)
        raise AssertionError("Should fail on row 2")
    except ValueError as exc:
        assert "row 2:" in str(exc)

    print("Exercise 01 verified successfully!")
