"""题目 22 参考答案：Pydantic 参数模型与批量工具调用。"""

from collections.abc import Iterable, Mapping

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator


class SearchArgs(BaseModel):
    """搜索工具的最小参数模型。"""

    query: str
    model_config = ConfigDict(extra="forbid")

    @field_validator("query")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("query cannot be blank")
        return value


def search(args: SearchArgs) -> str:
    """返回一个确定性的 fake 搜索结果。"""

    return f"search:{args.query}"


def search_many(values: Iterable[Mapping[str, object]]) -> list[str]:
    """把字典逐个校验后调用搜索工具。"""

    return [search(SearchArgs.model_validate(value)) for value in values]


class ToolResult(BaseModel):
    """工具统一结果 envelope，成功与失败字段互斥。"""

    success: bool
    value: str | None = None
    error: str | None = None

    @field_validator("error")
    @classmethod
    def clean_error(cls, value: str | None) -> str | None:
        return value.split(":", 1)[0] if value else value


def safe_search(value: Mapping[str, object]) -> ToolResult:
    """把参数或执行异常转换为不泄露细节的结果。"""

    try:
        return ToolResult(success=True, value=search(SearchArgs.model_validate(value)))
    except (ValidationError, Exception) as error:  # noqa: BLE001
        return ToolResult(success=False, error=type(error).__name__)


def tool_schema() -> dict[str, object]:
    """导出适合模型工具调用的 JSON schema。"""

    return {"name": "search", "parameters": SearchArgs.model_json_schema()}


def format_result(result: ToolResult) -> dict[str, object]:
    """只导出非空字段，便于网络响应。"""

    return {key: value for key, value in result.model_dump().items() if value is not None}


if __name__ == "__main__":
    assert search(SearchArgs(query=" hi ")) == "search:hi"
    assert search_many([{"query": "a"}, {"query": "b"}]) == ["search:a", "search:b"]
    assert safe_search({"query": "x"}).success
    assert not safe_search({"query": "", "extra": 1}).success
