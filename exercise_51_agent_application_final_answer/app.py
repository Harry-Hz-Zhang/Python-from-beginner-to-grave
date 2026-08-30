"""FastAPI 适配层：lifespan、鉴权、request-id、JSON 和 SSE。"""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import asdict
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse, StreamingResponse

from .models import AgentRequest
from .service import AgentService, encode_sse


def create_app(service: AgentService, api_key: str) -> FastAPI:
    """创建可注入 service 的应用，测试不需要真实网络。"""

    if not api_key.strip():
        raise ValueError("api_key cannot be blank")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        await service.close()

    app = FastAPI(title="Final Agent Exam", lifespan=lifespan)

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("X-Request-ID", "").strip() or str(uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    def authenticate(x_api_key: str | None, authorization: str | None) -> None:
        bearer = authorization.removeprefix("Bearer ") if authorization and authorization.startswith("Bearer ") else None
        if x_api_key != api_key and bearer != api_key:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthenticated")

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready")
    async def ready():  # type: ignore[no-untyped-def]
        if service.closed:
            return JSONResponse({"status": "not_ready"}, status_code=503)
        return {"status": "ready"}

    @app.post("/v1/agent/runs")
    async def run_agent(
        body: AgentRequest,
        request: Request,
        x_api_key: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> JSONResponse:
        authenticate(x_api_key, authorization)
        if body.request_id is None:
            body = body.model_copy(update={"request_id": request.state.request_id})
        result = await service.run(body)
        return JSONResponse(asdict(result), status_code=200 if result.success else 502)

    @app.post("/v1/agent/runs/stream")
    async def stream_agent(
        body: AgentRequest,
        request: Request,
        x_api_key: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> StreamingResponse:
        authenticate(x_api_key, authorization)
        if body.request_id is None:
            body = body.model_copy(update={"request_id": request.state.request_id})

        async def generate():  # type: ignore[no-untyped-def]
            async for event in service.stream(body):
                yield encode_sse(event)

        return StreamingResponse(generate(), media_type="text/event-stream")

    return app
