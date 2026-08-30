"""题目 10 参考答案：工具注册、元数据与安全错误 envelope。"""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """工具的公开元数据与实现。"""

    name: str
    description: str
    function: Callable[[str], str]


class ToolRegistry:
    """按名称保存并调用同步文本工具。"""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, name: str, function: Callable[[str], str], description: str = "") -> None:
        """注册工具，名称重复时拒绝覆盖。"""

        if not name.strip():
            raise ValueError("tool name cannot be blank")
        if name in self._tools:
            raise ValueError(f"tool already registered: {name}")
        self._tools[name] = ToolSpec(name, description.strip(), function)

    def call(self, name: str, text: str) -> str:
        """调用指定工具。"""

        return self._tools[name].function(text)

    def names(self) -> tuple[str, ...]:
        """返回注册顺序快照。"""

        return tuple(self._tools)

    def remove(self, name: str) -> None:
        """删除工具；未知名称交给 dict 抛 KeyError。"""

        del self._tools[name]

    def describe(self) -> tuple[ToolSpec, ...]:
        """返回不可变的规格快照。"""

        return tuple(self._tools.values())

    def safe_call(self, name: str, text: str) -> dict[str, object]:
        """把未知工具与工具异常转换为统一结果，不泄露 traceback。"""

        try:
            return {"ok": True, "value": self.call(name, text)}
        except Exception as error:  # noqa: BLE001 - 工具边界统一隔离
            return {"ok": False, "error": type(error).__name__}


if __name__ == "__main__":
    registry = ToolRegistry()
    registry.register("upper", str.upper, "uppercase")
    registry.register("lower", str.lower, "lowercase")
    assert registry.call("upper", "hi") == "HI"
    assert registry.names() == ("upper", "lower")
    registry.remove("lower")
    assert registry.names() == ("upper",)
    assert registry.describe()[0].description == "uppercase"
    assert registry.safe_call("missing", "x")["ok"] is False
