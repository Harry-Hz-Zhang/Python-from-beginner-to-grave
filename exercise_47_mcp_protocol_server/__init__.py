"""题目 47：最小 MCP 风格 JSON-RPC 工具服务。

只练协议 dispatcher，不做 resources、网络端口或 SDK 集成。【必须定义】``ToolSpec``、
``McpProtocolError``、``McpServer.register_tool`` 和异步 ``handle``，支持
``initialize``、``tools/list``、``tools/call`` 三种方法及 notification。tools/call
只接受对象参数。【必须掌握】检查 schema 的 required 与 ``additionalProperties=false``；同步/异步
handler 都要支持，handler 异常返回通用错误且不泄露细节，工具按名称稳定排序。
【验收】至少测试初始化、列表、调用、参数缺失/多余、未知方法、权限、notification 和异常隔离。
"""

__all__: list[str] = []

# 进阶验收：增加 JSON-RPC id 关联、取消 notification、工具超时、schema enum/类型校验和审计日志。

# ============================================================================
# MCP 入门：本题实现“最小 MCP 风格协议”，没有导入官方 mcp SDK
# ============================================================================
# MCP（Model Context Protocol）建立在 JSON-RPC 思路上；先理解消息形状，再考虑 SDK：
#
#     {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
#     {"jsonrpc": "2.0", "id": 1, "result": {"tools": [...]}}
#     {"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "method not found"}}
#
# - request 必须有 jsonrpc、method；id 用来把 response 和 request 对上。
# - notification 没有 id，服务端处理后不返回 response。
# - params 通常是对象；``tools/call`` 还要检查 required 和 additionalProperties=false。
# - 本题的 ``McpServer.handle`` 用标准库完成 dispatcher；工具异常要隔离，不能泄露堆栈。
# - pyproject.toml 虽声明 ``mcp`` 包，但 1–50 题没有直接使用官方客户端/服务端；
#   以后迁移 SDK 时仍要保留本题练习的鉴权、超时和错误边界。
