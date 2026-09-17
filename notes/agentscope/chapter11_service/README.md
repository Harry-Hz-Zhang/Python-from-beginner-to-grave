# 第十一章：企业级智能体服务与生产部署 (Agent Service, Channels & Web UI)

## 1. 原生服务化底座：`agentscope.app`

在 AgentScope 2.0 中，官方将原独立的 `agentscope-runtime` 项目全量合并进主代码库，正式提供开箱即用的企业级后端工厂函数 **`create_app()`**。

### 1.1 企业级核心特性支持
* **多租户与多会话隔离 (Multi-Tenancy & Multi-Session)**：原生支持组织（Org）、团队（Group）与独立会话（Session）在物理或逻辑上的权限隔离。
* **长耗时工具后台卸载与异步唤醒 (`bg_tool`)**：避免大规模文件解析、模型微调等长达数分钟的工具阻塞 HTTP 连接。
* **全平台即时通讯集成**：开箱即用支持飞书 (Lark)、钉钉 (DingTalk)、Discord 机器人接入。
* **现代 Web UI**：配备基于现代前端框架构建的可视化控制台（支持多会话、思考流折叠、HITL 审批弹窗）。

---

## 2. 后台任务与异步唤醒机制 (`bg_tool`)

```
Client (HTTP/SSE)                    FastAPI Service                     Agent / Worker
       │                                   │                                    │
       ├─► 发起复杂分析请求 ─────────────►│                                    │
       │                                   ├─► 识别为后台长任务 (bg_tool) ────►│
       │◄─ 立即返回 202 Accepted ──────────┤                                    │ (异步工作进程中执行)
       │   (附带 task_id，连接不阻塞)       │                                    │
       │                                   │                                    ▼
       │                                   │◄─ 任务完成，主动通知唤醒 ──────────┤
       │◄─ 通过 SSE/Webhook 推送最终结论 ──┤
```

---

## 3. 章节实战代码导读

见 `11_production_service_lab.py`：
1. **基于 FastAPI 的极简 Agent Service**：搭建具备 SSE 流式响应的端点。
2. **长耗时工具后台任务卸载与唤醒模拟**：体验非阻塞异步任务执行。
3. **多租户状态隔离验证**：验证不同 session_id 下记忆与工具状态的绝对隔离。
