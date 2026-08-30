"""题目 29 参考答案：浅层与递归字段脱敏。"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass


def sanitize(
    data: Mapping[str, object], hidden: Iterable[str] = ("token", "secret")
) -> dict[str, object]:
    """复制字典并替换第一层敏感字段。"""

    fields = set(hidden)
    return {key: "***" if key in fields else value for key, value in data.items()}


def sanitize_nested(
    data: Mapping[str, object], hidden: Iterable[str] = ("token", "secret")
) -> dict[str, object]:
    """递归处理字典和列表，原对象保持不变。"""

    fields = set(hidden)

    def clean(value: object) -> object:
        if isinstance(value, Mapping):
            return {
                key: "***" if key in fields else clean(item)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [clean(item) for item in value]
        return value

    return clean(data)  # type: ignore[return-value]


@dataclass(frozen=True, slots=True)
class SanitizePolicy:
    hidden: frozenset[str] = frozenset({"token", "secret", "password", "api_key"})
    max_depth: int = 8
    max_string: int = 4096


_DEFAULT_POLICY = SanitizePolicy()


def sanitize_with_policy(data: Mapping[str, object], policy: SanitizePolicy = _DEFAULT_POLICY) -> dict[str, object]:
    """大小写不敏感、带深度与长度上限的递归脱敏。"""

    if policy.max_depth < 0 or policy.max_string < 0:
        raise ValueError("invalid sanitize policy")
    seen: set[int] = set()

    def clean(value: object, depth: int) -> object:
        if depth > policy.max_depth:
            return "[TRUNCATED]"
        if isinstance(value, Mapping):
            if id(value) in seen:
                raise ValueError("cyclic data")
            seen.add(id(value))
            result = {key: ("***" if key.lower() in policy.hidden else clean(item, depth + 1)) for key, item in value.items()}
            seen.remove(id(value))
            return result
        if isinstance(value, (list, tuple, set)):
            return [clean(item, depth + 1) for item in value]
        return value[: policy.max_string] if isinstance(value, str) else value

    return clean(data, 0)  # type: ignore[return-value]


if __name__ == "__main__":
    source = {"token": "x", "nested": [{"secret": "y"}]}
    assert sanitize(source) == {"token": "***", "nested": [{"secret": "y"}]}
    assert sanitize_nested(source) == {"token": "***", "nested": [{"secret": "***"}]}
    assert source["token"] == "x"
