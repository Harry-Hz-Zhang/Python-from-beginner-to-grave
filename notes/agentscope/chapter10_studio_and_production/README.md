# 第十章：工程落地、可视化可观测性与安全沙箱 (Studio & Production)

## 1. 章节导读

从开发环境的原型代码到生产级交付，智能体应用必须经受高并发、长链路追踪、可观测性审计与安全隔离的多重考验。

AgentScope 在 1.0 版本中构建了完整的工程化闭环生态：
- **可观测性与 AgentScope Studio (`as_studio`)**：内置对 OpenTelemetry 标准的原生支持，通过 `agentscope.init(studio_url=...)` 或 `setup_tracing(endpoint=...)` 一键采集智能体多轮推演耗时、Prompt 实际消耗、Token 成本与工具调用详情。
- **标准化工具协议 (MCP - Model Context Protocol)**：内置 `StdIOStatefulClient` 与 `HttpStatelessClient`，支持将 Anthropic 推出的 MCP 外部工具源无缝挂载到 AgentScope 的 `Toolkit`。
- **企业级服务化封装 (FastAPI & SSE)**：将 AgentScope 状态机与工作流封装为标准的 RESTful API 与 Server-Sent Events (SSE) 流式推送接口，便于前端 Web 界面以打字机效果实时呈现。

---

## 2. 生产架构全景流

```mermaid
graph TD
    Client["前端 Web 应用 / 移动端"] --> API["FastAPI 生产网关 (SSE 流式打字机)"]
    
    subgraph CoreService ["AgentScope 业务集群"]
        API --> SessionMgr["JSON / Redis Session (多租户隔离)"]
        SessionMgr --> Agent["ReActAgent / Pipeline"]
        Agent --> Toolkit["Toolkit (工具箱)"]
        Toolkit --> MCP["MCP 协议客户端 (StdIO / HTTP)"]
    end

    subgraph Observability ["可观测中心"]
        Agent -. OTel Tracing .-> Studio["AgentScope Studio 看板"]
        Agent -. Metric .-> Prometheus["Prometheus / Grafana"]
    end
```

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_tracing_and_studio_config.py`](01_tracing_and_studio_config.py) | 演示 AgentScope 1.0 分布式链路追踪 (`setup_tracing`) 与 Studio 运行时监控接入配置 |
| [`02_mcp_client_integration.py`](02_mcp_client_integration.py) | 演示 Model Context Protocol (MCP) 客户端装配与挂载到 `Toolkit` 扩展外部工具生态 |
| [`03_fastapi_production_sse.py`](03_fastapi_production_sse.py) | 演示基于 FastAPI 封装生产级多租户 Agent 接口，并通过 SSE 实现实时流式 Token 推送 |
