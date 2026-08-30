import time
from uuid import uuid4

from django.contrib.sites import middleware
from fastapi import FastAPI, APIRouter, Request, Depends, HTTPException, Header
from pydantic import BaseModel, field_validator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from starlette.responses import JSONResponse

router = APIRouter(prefix="/user", tags=["user"])

class EchoRequest(BaseModel):
    text: str

    @field_validator("text")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = str(value).strip()
        if not value:
            raise ValueError("text must not be empty")
        return value


class EchoResponse(BaseModel):
    items: list[str]

    @field_validator("items")
    @classmethod
    def valid_items(cls, value: list[str]) -> list[str]:
        if not value or any(not item.strip() for item in value):
            raise ValueError("items cannot be empty")
        return [item.strip() for item in value]


SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


async def router() -> APIRouter:
    app = FastAPI()

    @app.middleware("http")
    async def monitor_and_trace_middleware(request: Request, call_next):
        # 1.1 记录请求开始的时间戳
        start_time = time.perf_counter()

        # 1.2 处理全链路追踪 ID（如果客户端没传，就新生成一个）
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        print(f"[请求开始] {request.method} {request.url.path} | Request-ID: {request_id}")

        # 1.3 前置安全拦截示例（例如：拦截恶意 IP 或特定路径）
        client_ip = request.client.host if request.client else "unknown"
        if client_ip == "192.168.1.999":  # 假定的黑名单 IP
            return JSONResponse(status_code=403, content={"error": "IP is blocked"})

        # ==================== 【2. 移交下游处理】 ====================
        # 将请求交给下一个中间件或对应的路由函数执行
        # 代码会在此处“等待”路由函数计算完毕
        response = await call_next(request)

        # ==================== 【3. 后置逻辑 (Post-processing)】 ====================
        # 此时：路由函数已经执行完毕，拿到即将返回给客户端的 response 对象

        # 3.1 计算本次请求的总耗时（秒）
        process_time = time.perf_counter() - start_time

        # 3.2 修改响应头（将追踪 ID 和耗时注入到 HTTP Headers 中传回给客户端）
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.4f}s"

        # 3.3 记录请求完成日志
        print(f"[请求结束] 状态码: {response.status_code} | 耗时: {process_time:.4f}s")

        # 3.4 将最终的响应返回给客户端
        return response

    @app.get("/echo")
    async def echo(request: Request) -> dict[str, str]:
        ...

    def get_db():
        db = SessionLocal()  # 从连接池取出一个连接
        try:
            yield db  # 交付给路由函数使用
        finally:
            db.close()  # 请求结束，归还连接到连接池

    # 3. 路由接口使用依赖注入
    @app.get("/users")
    def get_users(db: Session = Depends(get_db)):
        return {"status": "success"}


    def get_current_user(authorization: str = Header(...)) -> dict:
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid Token format")
        token = authorization.split(" ")[1]
        if token != "secret-token-123":
            raise HTTPException(status_code=403, detail="Permission Denied")
        return {"user_id": 1001, "role": "admin"}

    # 路由只需声明依赖，即可直接拿到验证后的 user 对象
    @app.get("/user/me")
    def read_my_profile(current_user: dict = Depends(get_current_user)):
        return {"msg": "Success", "user": current_user}

    return app


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    with TestClient(router()) as client:
        response = client.post("/echo", json={"text": " hi "}, headers={"X-Request-ID": "demo"})
        assert response.json() == {"text": "hi"} and response.headers["X-Request-ID"] == "demo"
        assert client.post("/echo/batch", json={"items": [" a ", "b"]}).json() == {"items": ["a", "b"]}
        assert client.post("/echo", json={"text": " "}).status_code == 422

