# 第九章：分布式运行时与跨节点协同 (Distributed Multi-Agent & RPC)

## 1. 章节导读

当多智能体应用从单机原型走向工业级超大规模部署时，单机的 CPU、内存以及异构算力（如 GPU/NPU）往往会成为严重瓶颈。例如：
- 规划推理 Agent 需要部署在高配云端 GPU 服务器；
- 网络爬虫与数据采集 Agent 需要部署在分布式边缘节点集群；
- 沙箱代码执行 Agent 需要运行在严格的隔离专用沙盒节点。

为了打破单机资源边界，AgentScope 提出了**分布式智能体拓扑与 A2A (Agent-to-Agent) 跨节点协议**：
- **Actor 模型映射**：将每个分布式 Agent 视为网络上拥有独立 URI 的自治 Actor。
- **透明 RPC 代理 (Proxy Pattern)**：本地客户端调用 `await remote_agent(msg)` 时，语法与本地 Agent 完全一致，底层自动完成消息序列化、网络路由中转与反序列化还原。
- **A2A (Agent-to-Agent) 协议与服务发现**：基于 `AgentCard` 规范（支持本地文件解析 `FileAgentCardResolver` 或阿里注册中心 `NacosAgentCardResolver`），实现智能体的自省与跨集群发现。

---

## 2. A2A 分布式服务发现与协同架构

```mermaid
graph LR
    subgraph ClientHost ["客户端节点 / 编排中心"]
        LocalAgent["本地调度 Agent"]
        A2AStub["A2AAgent 代理桩 (Proxy)"]
        LocalAgent --> A2AStub
    end

    subgraph ServiceRegistry ["服务发现与注册中心"]
        Registry["AgentCard 注册表 (Nacos / File Resolver)"]
    end

    subgraph RemoteHost ["远程专用算力节点 (GPU/Sandbox)"]
        RemoteReal["远程业务 Agent (如 Qwen-Max-Coder)"]
    end

    A2AStub -- 1. 查询元数据与端点 --> Registry
    A2AStub -- 2. 异步网络调用 (gRPC / HTTP) --> RemoteReal
    RemoteReal -- 3. 返回 Msg 数据载荷 --> A2AStub
    A2AStub -- 4. 还原为本地 Msg --> LocalAgent
```

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_a2a_agent_card_resolver.py`](01_a2a_agent_card_resolver.py) | 演示 AgentScope 1.0 的 A2A (Agent-to-Agent) 协议、AgentCard 结构与服务自省机制 |
| [`02_async_rpc_proxy_pattern.py`](02_async_rpc_proxy_pattern.py) | 演示跨进程/跨机器 RPC 代理模式（透明序列化、网络分发、超时熔断与 Fallback 降级） |
