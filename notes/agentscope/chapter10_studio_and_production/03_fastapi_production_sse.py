"""AgentScope 1.0 FastAPI 生产服务化与 SSE 流式输出 Demo

知识点：
1. 将 AgentScope 智能体工程化封装为 FastAPI 生产接口
2. 实现 Server-Sent Events (SSE, text/event-stream) 流式打字机推送
3. 多租户会话与 Session 状态挂载
4. 包含内置的 httpx 异步客户端自测，验证流式数据传输
"""

import asyncio
import json
from collections.abc import AsyncGenerator

import httpx
from agentscope.agent import AgentBase
from agentscope.message import Msg
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel


# 1. 业务领域智能体定义
class ProductionConsultantAgent(AgentBase):
    """面向线上业务的咨询问答智能体"""

    def __init__(self, name: str = "OnlineAssistant") -> None:
        super().__init__()
        self.name = name

    async def reply(self, msg: Msg | None = None) -> Msg:
        text = msg.get_text_content() if msg else ""
        detailed_response = (
            f"您好！我是您的智能顾问 {self.name}。\n"
            f"已收到您的咨询：'{text}'。\n"
            "系统正在根据最新业务规范为您生成定制化解决方案，请稍候..."
        )
        return Msg(name=self.name, role="assistant", content=detailed_response)


# 2. FastAPI 应用定义与请求模型
app = FastAPI(title="AgentScope 生产级问答服务", version="1.0.0")
agent_instance = ProductionConsultantAgent()


class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    message: str


# 3. 核心流式生成器：模拟将 Agent 生成的消息流式切块为 SSE 事件
async def event_generator(user_msg_text: str) -> AsyncGenerator[str, None]:
    # 调用底层 AgentScope 智能体
    in_msg = Msg(name="Customer", role="user", content=user_msg_text)
    out_msg = await agent_instance(in_msg)
    full_text = out_msg.get_text_content()

    # 模拟逐字/逐词流式推送打字机效果
    chunks = [full_text[i:i + 6] for i in range(0, len(full_text), 6)]

    for chunk in chunks:
        await asyncio.sleep(0.05)  # 模拟网络与模型吐字间隔
        payload = json.dumps({"delta": chunk, "role": "assistant"}, ensure_ascii=False)
        # SSE 标准数据帧规范：以 "data: ...\n\n" 结尾
        yield f"data: {payload}\n\n"

    # 发送完成终止标志
    yield "data: [DONE]\n\n"


@app.post("/api/v1/chat/stream")
async def chat_stream_endpoint(req: ChatRequest) -> StreamingResponse:
    """提供标准的 Server-Sent Events (SSE) 流式接口"""
    return StreamingResponse(
        event_generator(req.message),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# 4. 独立运行测试函数：拉起轻量 HTTP 测试客户端验证流式接口
async def run_self_test() -> None:
    print("=== 演示 3：FastAPI 封装 AgentScope 与 SSE 流式自测 ===")
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        payload = {
            "user_id": "vip_user_88",
            "session_id": "sess_order_check",
            "message": "请问会员积分多久清零一次？"
        }
        print(f"\n>>> 发起 POST /api/v1/chat/stream 请求: '{payload['message']}'")

        async with client.stream("POST", "/api/v1/chat/stream", json=payload) as response:
            print(f">>> 响应状态码: {response.status_code}")
            print(f">>> 响应 Content-Type: {response.headers.get('content-type')}")
            print("\n>>> 客户端实时接收 SSE 打字机数据流：")

            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    content_chunk = line[len("data: "):].strip()
                    if content_chunk == "[DONE]":
                        print("\n\n>>> 收到 [DONE] 流式终止帧，传输结束！")
                        break
                    parsed = json.loads(content_chunk)
                    print(parsed.get("delta", ""), end="", flush=True)

    print("\n>>> 总结：通过 FastAPI + StreamingResponse，")
    print(">>> AgentScope 可以非常平滑地对接到任何现有的生产级 Web/前端系统！")


if __name__ == "__main__":
    asyncio.run(run_self_test())
