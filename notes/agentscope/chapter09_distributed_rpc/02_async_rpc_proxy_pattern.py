"""AgentScope 1.0 跨节点 RPC 代理模式 (Async RPC Proxy Pattern) Demo

知识点：
1. 分布式 Agent 代理模式 (Proxy Pattern) 设计
2. 继承 AgentBase 实现本地桩透明中转远程服务
3. 消息载荷网络序列化 (Msg.to_dict) 与反序列化恢复
4. 超时防护 (Timeout) 与降级容灾机制 (Fallback)
"""

import asyncio
from collections.abc import Sequence

from agentscope.agent import AgentBase
from agentscope.message import Msg


class AsyncRPCProxyAgent(AgentBase):
    """远程智能体本地 RPC 代理桩：对外提供透明的 AgentBase 接口"""

    def __init__(
        self,
        name: str,
        remote_endpoint: str,
        timeout_seconds: float = 2.0
    ) -> None:
        super().__init__()
        self.name = name
        self.remote_endpoint = remote_endpoint
        self.timeout_seconds = timeout_seconds

    async def _send_remote_rpc_call(self, payload_dict: dict) -> dict:
        """模拟通过 gRPC / HTTP 跨网络发送序列化消息至远程节点"""
        # 模拟网络往返耗时
        await asyncio.sleep(0.1)

        # 模拟远程 GPU 节点执行返回的 Msg 字典
        remote_response_dict = {
            "id": "remote_resp_8899",
            "name": self.name,
            "role": "assistant",
            "content": f"[来自远程计算节点 {self.remote_endpoint}] 已成功完成深度并行矩阵推演！",
            "metadata": {"remote_node": "gpu-worker-01", "execution_time_ms": 95},
            "timestamp": "2026-09-17 00:00:00"
        }
        return remote_response_dict

    async def reply(self, msg: Msg | Sequence[Msg] | None = None) -> Msg:
        """本地调用透明触发 RPC 远端请求"""
        # 1. 序列化消息
        payload = msg.to_dict() if isinstance(msg, Msg) else {}

        print(f"📡 [{self.name} RPC 桩] 正在将消息序列化并发送至远程端点: {self.remote_endpoint}...")

        try:
            # 2. 发起带超时的异步 RPC 请求
            res_dict = await asyncio.wait_for(
                self._send_remote_rpc_call(payload),
                timeout=self.timeout_seconds
            )
            # 3. 将远程返回的数据载荷反序列化恢复为本地 Msg
            return Msg.from_dict(res_dict)

        except TimeoutError:
            print(f"⚠️ [{self.name} RPC 桩] 远程调用超时，触发本地熔断降级！")
            return Msg(
                name=self.name,
                role="assistant",
                content="[服务降级] 远程大算力节点响应超时，已切换至本地轻量备用方案。",
                metadata={"fallback": True}
            )


async def demo_rpc_proxy() -> None:
    print("=== 演示 2：跨节点 RPC 代理透明中转与容错 ===")

    # 1. 创建指向远程集群的代理 Agent 实例
    remote_math_agent = AsyncRPCProxyAgent(
        name="RemoteClusterMatrixSolver",
        remote_endpoint="rpc://10.240.0.18:9090",
        timeout_seconds=1.0
    )

    # 2. 本地准备计算指令
    query = Msg(
        name="LocalClient",
        role="user",
        content="请求解算 10000x10000 稀疏矩阵的特征向量。"
    )

    print(f">>> 发送本地请求: '{query.content}'")

    # 3. 像调用普通本地 Agent 一样直接 await 调用代理桩
    response = await remote_math_agent(query)

    print("\n" + "=" * 50)
    print(f"收到回复发言者: {response.name}")
    print(f"内容详情: {response.content}")
    print(f"元数据标签: {response.metadata}")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(demo_rpc_proxy())
