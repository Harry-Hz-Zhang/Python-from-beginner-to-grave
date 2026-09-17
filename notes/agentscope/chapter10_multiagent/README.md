# 第十章：多智能体协同新范式 (Agent Team, SOP & GoalPipeline)

## 1. 从 1.x MsgHub 到现代 Agent Team

在 1.x 时代，多智能体协同主要依托 `msghub`（群聊广播上下文管理器）或固定的 `SequentialPipeline`（顺序管道）。
在复杂现实场景中，这种静态广播暴露出致命缺陷：
* **信息信噪比低**：每个 Agent 都会收到全部广播消息，极易被无关噪音冲昏上下文。
* **无法动态派生子任务**：大模型无法根据需求临时招募专家，任务分配缺乏弹性。

AgentScope 2.0 确立了面向真实工程的**三大协同范式**：
1. **Agent Team（Leader-Worker 拓扑）**：Leader 智能体规划分解，按需拉起 `SubAgentTemplate` 角色实例，完成任务后动态回收。
2. **GoalPipeline（官方内置一等公民管道）**：包含 Executor（执行者）与 Verifier（验收者）的双体闭环机制。
3. **SOPEngine（工业级标准作业程序）**：阶段性里程碑与严格的准入/准出检验。

---

## 2. 核心架构与协议

### 2.1 `GoalPipeline` 运行机制
依托 `PipelineProtocol` 接口规范：
```
User Goal ──► [ Executor Agent ] ──► Draft Plan / Code
                     ▲                         │
                     │ (Retry on Failed)       ▼
              [ Feedback / Bug ] ◄── [ Verifier Agent ] ──► (Passed) ──► Output
                                               │
                                               ▼ (Impossible)
                                         Immediate Abort (避免无效重试)
```
* **三态判定裁决 (`Literal["pass", "fail", "impossible"]`)**：
  - `pass`：达成质量红线，准予交付输出。
  - `fail`：发现缺陷，携带精确错误日志反馈打回给 Executor 重新修改。
  - `impossible`：识别出需求存在逻辑自相矛盾或由于外部不可抗力（如无网络/无写权限）根本无法达成，**立即终止流水线**，避免耗尽 `max_retries` 造成无谓的 Token 消耗。

### 2.2 工业级 SOP 状态机 (`SOPEngine`)
针对严肃业务流程（代码发布、财务清算）：
* `SOP`：静态定义工作流步骤。
* `SOPStep`：单步骤逻辑与准出检验断言。
* `SOPRunState`：支持在进程中断、容器重启时无缝断点续跑的状态快照。

---

## 3. 章节实战代码导读

见 `10_agent_team_sop_lab.py`：
1. **Leader-Worker 研发团队协同**：架构师派发任务，程序员写代码，测试员验收。
2. **GoalPipeline 双体闭环验证**：执行者自迭代直至验收者给出 PASS。
3. **SOP 状态机多阶段推演**：从需求评审到 Lint、单元测试的确定性流转。
