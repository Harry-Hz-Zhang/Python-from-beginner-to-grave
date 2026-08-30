"""题目 22：用 Pydantic 校验工具参数。

工具调用先校验参数，再执行函数。本题只定义一个参数模型和一个同步工具，不做权限、超时、
ToolResult 或动态 schema。

【必须定义】
``class SearchArgs(BaseModel)``：字段 ``query: str``，去掉首尾空白且不能为空；
``search(args: SearchArgs) -> str``：返回 ``f"search:{args.query}"``。
``search_many(values: Iterable[Mapping[str, object]]) -> list[str]``：逐个构造 SearchArgs 并调用 search，
非法项的 ``ValidationError`` 直接传播。

建议先只写模型并在交互环境调用 ``SearchArgs(query=" hi ")``，观察校验器如何把输入变成干净的字符串。

【必须掌握】``BaseModel``、字段校验、实例属性和类型注解。

【进阶扩展】新增 ``ToolResult``（success/value/error）和 ``safe_search``：参数校验错误转为结构化失败，
工具执行异常不得泄露堆栈；为 ``SearchArgs`` 配置 ``extra="forbid"`` 并导出 JSON schema，模拟 OpenAI tool schema。
【验收】增加额外字段拒绝、schema required、成功/失败互斥、异常隔离和批量顺序。至少 12 个断言。
"""

__all__: list[str] = []

# ============================================================================
# Pydantic v2 入门（工具参数边界）
# ============================================================================
# ``BaseModel`` 根据类型注解解析输入；先校验，再执行工具，避免把脏参数传到业务层：
#
#     from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
#
#     class SearchArgs(BaseModel):
#         model_config = ConfigDict(extra="forbid")
#         query: str = Field(min_length=1, max_length=200)
#         limit: int = Field(default=10, ge=1, le=100)
#
# - ``@field_validator("query")`` 可 strip 并在空字符串时 raise ValueError；返回值会写回模型。
# - ``Field`` 参数常见有 default、``...``（必填）、ge/le、min_length/max_length、description。
# - ``ConfigDict(extra="forbid")`` 拒绝多余字段，适合工具调用安全边界。
# - ``model_validate(data)`` 构造模型，``model_dump()`` 转普通 dict，
#   ``model_json_schema()`` 导出 JSON Schema；失败统一抛 ``ValidationError``。
