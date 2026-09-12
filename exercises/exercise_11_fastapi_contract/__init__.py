"""题目 11：FastAPI 的最小 JSON 接口。

现在开始接触 Web，但一次只学一个概念：请求模型、路由和 JSON 响应。不加入鉴权、异常中间件、
数据库或真实 LLM。请使用项目已有的 FastAPI 和 Pydantic，在 ``solution.py`` 中完成接口。

【必须定义】
1. ``class EchoRequest(BaseModel)``：字段 ``text: str``，去掉首尾空白后不能为空。
2. ``create_app() -> FastAPI``：注册 ``POST /echo``，接收 EchoRequest，返回 ``{"text": <清理后的文本>}``；
   注册 ``GET /health``，返回 ``{"status": "ok"}``。

【必须掌握】``BaseModel``、路由装饰器、请求体、字典 JSON 响应、``TestClient``。

【进阶扩展】在不破坏原接口的前提下增加工程契约：
3. ``EchoBatchRequest`` 包含 ``items: list[str]``，``POST /echo/batch`` 逐项清理并返回 ``{"items": [...]}``；
   空列表或含空白项返回 422。
4. ``create_app`` 注册 HTTP middleware，为每次响应添加 ``X-Request-ID``（允许客户端传入合法 id，否则生成 UUID），
   异常响应统一为 ``{"detail": ...}``，不得返回堆栈。

【必须掌握】嵌套 Pydantic 模型、FastAPI middleware、请求头和 TestClient 的契约断言。

【验收】除基础场景外，增加批量校验、请求 id 透传/生成、响应头、404 和异常 envelope。至少 12 个断言。
"""

__all__: list[str] = []

# ============================================================================
# FastAPI + Pydantic 入门（本题实际使用的第三方库）
# ============================================================================
# FastAPI 负责“路由和 HTTP 生命周期”，Pydantic 负责“请求数据校验”。项目已经在
# pyproject.toml 声明依赖，先执行 ``uv sync``，不要在每个题目里重复安装。
#
#     from fastapi import FastAPI
#     from pydantic import BaseModel, field_validator
#
#     class EchoRequest(BaseModel):
#         text: str
#         @field_validator("text")
#         @classmethod
#         def clean(cls, value: str) -> str:
#             value = value.strip()
#             if not value:
#                 raise ValueError("text cannot be blank")
#             return value
#
#     app = FastAPI()
#     @app.post("/echo")
#     async def echo(request: EchoRequest) -> dict[str, str]:
#         return {"text": request.text}
#
# - ``FastAPI()`` 创建应用；``@app.get/post(path)`` 把函数注册为路由。
# - 路由参数写成 Pydantic 模型时，FastAPI 自动解析 JSON 并在失败时返回 422。
# - ``Request`` 可读取 headers/method/url；middleware 用 ``await call_next(request)``。
# - ``TestClient(app)`` 是同步测试客户端；不需要启动真实 uvicorn 服务器。
# - Pydantic v2 常见方法：``model_validate(data)``、``model_dump()``、
#   ``model_json_schema()``；非法输入抛 ``ValidationError``。
