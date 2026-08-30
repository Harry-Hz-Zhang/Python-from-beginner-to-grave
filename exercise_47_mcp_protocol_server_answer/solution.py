"""题目 47 参考答案：内存 JSON-RPC 工具 dispatcher。"""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass, field

Handler = Callable[[Mapping[str, object]], Awaitable[object] | object]


@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    description: str
    input_schema: Mapping[str, object]
    handler: Handler
    allowed_roles: frozenset[str] = field(default_factory=frozenset)


class McpProtocolError(ValueError):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class McpServer:
    def __init__(self, name: str, version: str = "1.0", *, tools: Iterable[ToolSpec] = ()) -> None:
        if not name.strip():
            raise ValueError("name is required")
        self.name, self.version, self._tools = name, version, {}
        for tool in tools:
            self.register_tool(tool)

    def register_tool(self, tool: ToolSpec) -> None:
        if not tool.name.strip() or tool.name in self._tools:
            raise ValueError("duplicate or blank tool name")
        self._tools[tool.name] = tool

    @staticmethod
    def _error(request_id: object, error: McpProtocolError) -> dict[str, object]:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": error.code, "message": error.message}}

    async def handle(self, request: Mapping[str, object], *, role: str | None = None) -> dict[str, object] | None:
        notification = "id" not in request
        request_id = request.get("id")
        try:
            if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
                raise McpProtocolError(-32600, "invalid request")
            method = request["method"]
            if method == "initialize":
                result: object = {"name": self.name, "version": self.version, "capabilities": {"tools": {}}}
            elif method == "tools/list":
                result = {
                    "tools": [
                        {"name": t.name, "description": t.description, "inputSchema": dict(t.input_schema)}
                        for t in sorted(self._tools.values(), key=lambda x: x.name)
                    ]
                }
            elif method == "tools/call":
                result = await self._call(request.get("params"), role)
            else:
                raise McpProtocolError(-32601, "method not found")
            return None if notification else {"jsonrpc": "2.0", "id": request_id, "result": result}
        except McpProtocolError as error:
            return None if notification else self._error(request_id, error)
        except Exception:
            return None if notification else self._error(request_id, McpProtocolError(-32000, "server error"))

    async def _call(self, params: object, role: str | None) -> object:
        if (
            not isinstance(params, Mapping)
            or not isinstance(params.get("name"), str)
            or not isinstance(params.get("arguments", {}), Mapping)
        ):
            raise McpProtocolError(-32602, "invalid params")
        tool = self._tools.get(params["name"])
        if tool is None:
            raise McpProtocolError(-32602, "unknown tool")
        if tool.allowed_roles and role not in tool.allowed_roles:
            raise McpProtocolError(-32001, "forbidden")
        arguments = params["arguments"]
        required = tool.input_schema.get("required", [])
        if any(key not in arguments for key in required):
            raise McpProtocolError(-32602, "missing required argument")
        if tool.input_schema.get("additionalProperties") is False:
            allowed = set(tool.input_schema.get("properties", {}))
            if any(key not in allowed for key in arguments):
                raise McpProtocolError(-32602, "unknown argument")
        value = tool.handler(arguments)
        return await value if inspect.isawaitable(value) else value

    def tool_names(self) -> tuple[str, ...]:
        """返回稳定排序的工具名称快照。"""

        return tuple(sorted(self._tools))


if __name__ == "__main__":

    async def demo() -> None:
        server = McpServer("demo", tools=[ToolSpec("echo", "echo", {"type": "object"}, lambda a: dict(a))])
        response = await server.handle(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "echo", "arguments": {"x": 1}}}
        )
        assert response and response["result"] == {"x": 1}

    import asyncio

    asyncio.run(demo())
