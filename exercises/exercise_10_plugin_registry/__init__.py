"""题目 10：用字典注册和调用 Agent 工具。

本题把“工具名”映射到 Python 函数，只练字典和可调用对象，不做 Protocol、动态导入或错误隔离。

【必须定义】
``class ToolRegistry``，提供：
``register(name: str, function: Callable[[str], str]) -> None``（重复名称抛 ``ValueError``）；
``call(name: str, text: str) -> str``（未知名称抛 ``KeyError``）。
``names() -> tuple[str, ...]``：按注册顺序返回不可变名称快照；``remove(name: str) -> None``：删除工具，
未知名称抛 ``KeyError``。

内部只需要一个 ``dict[str, Callable[[str], str]]``。先实现注册，再实现查字典和调用，不需要基类。

【必须掌握】字典、函数对象、``Callable``、``KeyError`` 和 ``ValueError``。

【进阶扩展】为工具注册表增加元数据和错误隔离：
3. ``@dataclass(frozen=True) class ToolSpec``：保存 ``name``、``description``、``function``。
4. ``register`` 增加可选 description；``describe()`` 返回按注册顺序的不可变规格快照。
5. ``safe_call(name, text) -> dict[str, object]``：成功返回 ``{"ok": True, "value": ...}``，未知工具或工具异常
   返回 ``{"ok": False, "error": <异常类型>}``，不得泄露 traceback。

【必须掌握】冻结 dataclass、字典快照、异常边界和稳定的响应 envelope。

【验收】除基础场景外，增加描述信息、快照隔离、工具异常、未知工具和空名称校验。至少 14 个断言。
"""

__all__: list[str] = []
