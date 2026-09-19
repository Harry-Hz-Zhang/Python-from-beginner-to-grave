from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, Request
from pydantic import BaseModel, field_validator


class EchoRequest(BaseModel):
    """单条回显请求契约模型。
    
    【Pydantic v2 校验机制】：
    使用 @field_validator("text") 类方法在请求到达路由前对字段进行拦截与清洗：
    1. 去除字符串首尾的空白字符（空格、制表符、换行符）；
    2. 若清理后为空字符串，抛出 ValueError，FastAPI 将自动捕获该异常并向客户端返回 422 Unprocessable Entity；
    3. 校验通过后返回清洗后的字符串，供下游业务函数直接使用。
    """

    text: str

    @field_validator("text")
    @classmethod
    def non_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("text cannot be blank")
        return cleaned


class EchoBatchRequest(BaseModel):
    """批量回显请求契约模型。
    
    【批量数据一致性校验】：
    1. 列表不能为空（len(items) > 0）；
    2. 列表中不允许包含纯空白或空字符串项；
    3. 逐项清理字符串首尾空白，返回清洗后的全新列表。
    """

    items: list[str]

    @field_validator("items")
    @classmethod
    def valid_items(cls, value: list[str]) -> list[str]:
        if not value or any(not item.strip() for item in value):
            raise ValueError("items cannot be empty or contain blank entries")
        return [item.strip() for item in value]


def create_app() -> FastAPI:
    """应用工厂函数：创建并配置 FastAPI 应用实例。
    
    【企业级中间件与路由生命周期】：
    1. 全链路追踪中间件（HTTP Middleware）：
       在微服务或 Agent 网关中，每一个请求都必须具备全局唯一的 Request ID。
       - 客户端传入了 `X-Request-ID` 时优先复用透传，便于跨服务链路追踪；
       - 若客户端未传入或为空，服务端使用 `uuid4()` 动态生成；
       - 执行 `await call_next(request)` 将控制权交付下游路由处理；
       - 拿到下游响应后，在响应头中强制注入 `X-Request-ID`，确保调用方可追溯。
    2. 核心路由定义：
       - `POST /echo`：接收 EchoRequest，返回已清洗后的文本字典 `{"text": request.text}`；
       - `POST /echo/batch`：接收 EchoBatchRequest，返回批量结果字典 `{"items": request.items}`；
       - `GET /health`：健康检查接口，返回 `{"status": "ok"}`。
    """
    app = FastAPI(title="Agent Echo Service")

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        """请求追踪中间件：透传或生成 X-Request-ID。"""
        # 读取客户端请求头，去除空白，不存在则生成新 UUID
        request_id = request.headers.get("X-Request-ID", "").strip() or str(uuid4())
        response = await call_next(request)
        # 将追踪标识回写到响应头中
        response.headers["X-Request-ID"] = request_id
        return response

    @app.post("/echo")
    def echo(request: EchoRequest) -> dict[str, str]:
        """单条文本清洗回显接口。"""
        return {"text": request.text}

    @app.post("/echo/batch")
    def echo_batch(request: EchoBatchRequest) -> dict[str, list[str]]:
        """批量文本清洗回显接口。"""
        return {"items": request.items}

    @app.get("/health")
    def health() -> dict[str, str]:
        """探针健康检查接口。"""
        return {"status": "ok"}

    return app


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    # 模块自测断言（使用 TestClient 进行基于 ASGI 的同步内存测试，无需启动真实 uvicorn 端口）
    app_instance = create_app()
    with TestClient(app_instance) as client:
        # 1. 正常单条回显与 Request ID 透传测试
        resp = client.post("/echo", json={"text": "  hello agent  "}, headers={"X-Request-ID": "trace-101"})
        assert resp.status_code == 200
        assert resp.json() == {"text": "hello agent"}
        assert resp.headers["X-Request-ID"] == "trace-101"

        # 2. 单条回显生成默认 UUID 测试
        resp_gen_id = client.post("/echo", json={"text": "test"})
        assert resp_gen_id.status_code == 200
        assert len(resp_gen_id.headers.get("X-Request-ID", "")) > 0

        # 3. 单条空白文本 422 校验失败防御
        resp_invalid = client.post("/echo", json={"text": "   "})
        assert resp_invalid.status_code == 422

        # 4. 批量回显测试
        batch_resp = client.post("/echo/batch", json={"items": [" a ", " b\t", "c "]})
        assert batch_resp.status_code == 200
        assert batch_resp.json() == {"items": ["a", "b", "c"]}

        # 5. 批量空列表与含空元素 422 防御
        assert client.post("/echo/batch", json={"items": []}).status_code == 422
        assert client.post("/echo/batch", json={"items": ["valid", "  "]}).status_code == 422

        # 6. 健康检查路由
        health_resp = client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json() == {"status": "ok"}

    print("Exercise 11 verified successfully!")

