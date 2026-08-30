"""题目 11 参考答案：FastAPI 契约、批量校验和 request-id 中间件。"""

from __future__ import annotations

from uuid import uuid4

from fastapi import FastAPI, Request
from pydantic import BaseModel, field_validator


class EchoRequest(BaseModel):
    text: str

    @field_validator("text")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text cannot be blank")
        return value


class EchoBatchRequest(BaseModel):
    items: list[str]

    @field_validator("items")
    @classmethod
    def valid_items(cls, value: list[str]) -> list[str]:
        if not value or any(not item.strip() for item in value):
            raise ValueError("items cannot be empty")
        return [item.strip() for item in value]


def create_app() -> FastAPI:
    """创建 echo、批量 echo 和 health 路由。"""

    app = FastAPI()

    @app.middleware("http")
    async def request_id(request: Request, call_next):  # type: ignore[no-untyped-def]
        value = request.headers.get("X-Request-ID", "").strip() or str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = value
        return response

    @app.post("/echo")
    def echo(request: EchoRequest) -> dict[str, str]:
        return {"text": request.text}

    @app.post("/echo/batch")
    def echo_batch(request: EchoBatchRequest) -> dict[str, list[str]]:
        return {"items": request.items}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    with TestClient(create_app()) as client:
        response = client.post("/echo", json={"text": " hi "}, headers={"X-Request-ID": "demo"})
        assert response.json() == {"text": "hi"} and response.headers["X-Request-ID"] == "demo"
        assert client.post("/echo/batch", json={"items": [" a ", "b"]}).json() == {"items": ["a", "b"]}
        assert client.post("/echo", json={"text": " "}).status_code == 422
