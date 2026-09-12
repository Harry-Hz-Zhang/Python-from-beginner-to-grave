"""题目 20 参考答案：严格 JSON envelope 与批量健康状态。"""

from __future__ import annotations

import json
from collections.abc import Iterable
from copy import deepcopy
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True, slots=True)
class Health:
    status: str
    details: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.status, str) or not self.status.strip():
            raise ValueError("status cannot be blank")
        object.__setattr__(self, "details", deepcopy(self.details))


def to_json(value: Health) -> str:
    """将 Health 编码为保留中文的 JSON，并隔离 details。"""

    return json.dumps(asdict(value), ensure_ascii=False, sort_keys=True)


def from_json(raw: str) -> Health:
    """从 JSON 对象恢复对象，拒绝未知字段和错误类型。"""

    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("invalid health JSON") from error
    if not isinstance(value, dict) or set(value) - {"status", "details"}:
        raise ValueError("invalid health JSON")
    if not isinstance(value.get("status"), str):
        raise ValueError("status must be string")
    details = value.get("details", {})
    if not isinstance(details, dict):
        raise ValueError("details must be object")
    return Health(value["status"], details)


def encode_health_batch(values: Iterable[Health]) -> str:
    """编码健康状态数组。"""

    return json.dumps([asdict(value) for value in values], ensure_ascii=False)


def decode_health_batch(raw: str) -> list[Health]:
    """解码数组，并在坏项中报告索引。"""

    try:
        values = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("invalid health batch") from error
    if not isinstance(values, list):
        raise ValueError("health batch must be array")
    result: list[Health] = []
    for index, value in enumerate(values):
        try:
            result.append(from_json(json.dumps(value, ensure_ascii=False)))
        except ValueError as error:
            raise ValueError(f"item {index}: {error}") from error
    return result


if __name__ == "__main__":
    original = Health("正常", {"region": "cn"})
    assert from_json(to_json(original)) == original
    assert decode_health_batch(encode_health_batch([original])) == [original]
    try:
        from_json('{"status":"ok","extra":1}')
    except ValueError:
        pass
    else:
        raise AssertionError("unknown fields should fail")
