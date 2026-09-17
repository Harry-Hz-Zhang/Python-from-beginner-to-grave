# -*- coding: utf-8 -*-
"""AgentScope 2.0 企业级智能体服务 (FastAPI Agent Service & Background Tasks) 实战。

本脚本演示：
1. 原生 Agent Service 架构核心理念（多会话隔离与 FastAPI 生产化封装）。
2. SSE (Server-Sent Events) 打字机流式输出端点规范。
3. 长耗时工具后台卸载 (bg_tool) 与异步唤醒 (Asynchronous Agent Resume) 机制。
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


class BackgroundTaskManager:
    """模拟 AgentScope 2.0 后台任务管理器 (_background_task_manager)。

    【输入数据格式 (Input Format)】:
    {
        "task_id": "task_202609_compile_001",
        "tool_name": "build_docker_image",
        "args": {"tag": "v2.0-prod"}
    }

    【数据演变步骤 (Async Offload Pipeline)】:
    Step 1: 智能体识别该工具耗时极长 (如编译镜像耗时 5 秒)
    Step 2: 登记任务状态为 "RUNNING"，向前端立即返回 202 异步任务凭据
    Step 3: 后台 Worker 异步执行
    Step 4: 执行完成，触发 agent_resume 唤醒会话，推送完成通知

    【输出数据格式 (Output Format)】:
    {
        "status": "COMPLETED",
        "result": "Docker 镜像 v2.0-prod 构建成功 (耗时: 1.5s)"
    }
    """

    def __init__(self) -> None:
        self.tasks: dict[str, dict[str, Any]] = {}

    async def submit_long_running_task(self, task_id: str, tool_name: str, delay_seconds: float = 0.2) -> dict[str, str]:
        self.tasks[task_id] = {"status": "RUNNING", "tool": tool_name}
        print(f"  [后台管理器] 接收耗时任务 '{tool_name}' (ID: {task_id})，已转入后台非阻塞线程池...")

        asyncio.create_task(self._execute_task(task_id, delay_seconds))

        return {
            "status": "ACCEPTED",
            "task_id": task_id,
            "message": "任务已转入后台异步执行，前端连接立即释放，避免 HTTP 超时。",
        }

    async def _execute_task(self, task_id: str, delay_seconds: float) -> None:
        await asyncio.sleep(delay_seconds)
        self.tasks[task_id]["status"] = "COMPLETED"
        self.tasks[task_id]["result"] = f"任务 {task_id} 执行成功：生产包编译完成，体积 42MB。"
        print(f"\n  [后台通知] 任务 {task_id} 已在后台执行完毕！自动唤醒智能体恢复对话流。")


class SessionManager:
    """多租户多会话隔离管理器。"""

    def __init__(self) -> None:
        self.sessions: dict[str, list[str]] = {}

    def append_message(self, session_id: str, text: str) -> None:
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append(text)

    def get_history(self, session_id: str) -> list[str]:
        return self.sessions.get(session_id, [])


async def simulate_sse_endpoint(session_id: str, query: str, bg_manager: BackgroundTaskManager):
    """模拟 FastAPI 中的 SSE (Server-Sent Events) 打字机端点。"""
    print(f"\n[SSE 连接建立] Client 接入会话: {session_id}, Query: \"{query}\"")

    # 1. 流式思考
    yield f"event: thinking\ndata: {json.dumps({'delta': '分析需求中...'}, ensure_ascii=False)}\n\n"
    await asyncio.sleep(0.02)

    # 2. 识别为长耗时任务，触发后台卸载
    task_res = await bg_manager.submit_long_running_task(
        task_id=f"bg_{session_id}_01",
        tool_name="compile_firmware",
        delay_seconds=0.2,
    )
    yield f"event: bg_task_accepted\ndata: {json.dumps(task_res, ensure_ascii=False)}\n\n"
    await asyncio.sleep(0.02)

    # 3. 正常文本反馈
    yield f"event: message\ndata: {json.dumps({'text': '您的固件编译任务已在后台调度，您可继续询问其他问题。'}, ensure_ascii=False)}\n\n"


async def main() -> None:
    print("=" * 70)
    print("[SERVICE] 企业级智能体服务 (FastAPI & Background Task Offload) 实战")
    print("=" * 70)

    session_mgr = SessionManager()
    bg_mgr = BackgroundTaskManager()

    # 1. 验证多会话隔离
    print("[1. 验证多会话隔离]")
    session_mgr.append_message("user_session_A", "你好，我是财务部门负责人。")
    session_mgr.append_message("user_session_B", "你好，我是运维安全主管。")

    print(f"  - Session A 历史: {session_mgr.get_history('user_session_A')}")
    print(f"  - Session B 历史: {session_mgr.get_history('user_session_B')}")

    # 2. 演练 SSE 流式协议与后台任务卸载
    print("\n[2. 模拟 SSE 端点流式通信与后台任务转储]")
    async for sse_chunk in simulate_sse_endpoint("user_session_A", "请帮我编译生产环境固件", bg_mgr):
        for line in sse_chunk.strip().splitlines():
            print(f"    [SSE] {line}")

    # 3. 等待后台任务唤醒
    print("\n[3. 主进程继续处理其他工作，等待后台任务完成...]")
    await asyncio.sleep(0.3)

    task_final_state = bg_mgr.tasks.get("bg_user_session_A_01")
    print(f"\n[4. 检查后台任务终态]:\n  状态: {task_final_state.get('status')}, 产物: {task_final_state.get('result')}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
