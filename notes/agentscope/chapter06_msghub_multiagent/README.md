# 第六章：群聊中枢与多智能体广播拓扑 (MsgHub & Multi-Agent)

## 1. 章节导读

在传统的多智能体开发中，如果需要实现一个包含 $N$ 个智能体的群聊研讨室，开发者必须手动编写多层循环或发布订阅（Pub/Sub）机制，负责把每一个 Agent 的回复分发给其他 $N-1$ 个 Agent。这种做法极易产生漏发、死锁与状态不一致。

AgentScope 提出了革命性的通信中枢组件 —— **`MsgHub`**：
- **异步上下文管理器**：使用 `async with MsgHub(participants=[...], announcement=...) as hub:` 即可瞬间建立临时讨论组。
- **透明自动广播**：任何参与者在 Hub 内产生的 `reply()` 返回，都会被框架自动广播调用给同组内其余所有参与者的 `observe()` 接口。
- **动态生命周期**：支持通过 `hub.add(agent)` 动态拉人入群，以及通过 `hub.delete(agent)` 踢出或离开讨论。

---

## 2. MsgHub 广播通信拓扑图

```mermaid
sequenceDiagram
    autonumber
    participant Hub as MsgHub (广播中心)
    participant Host as 主持人 (Moderator)
    participant Pro as 正方辩手 (ProAgent)
    participant Con as 反方辩手 (ConAgent)
    participant Judge as 裁判评审 (JudgeAgent)

    Note over Hub, Judge: 进入 async with MsgHub(...)
    Hub-->>Host: 广播 announcement (议题发布)
    Hub-->>Pro: 广播 announcement (议题发布)
    Hub-->>Con: 广播 announcement (议题发布)
    Hub-->>Judge: 广播 announcement (议题发布)

    Host->>Pro: 点名发言
    Pro->>Hub: 输出立论观点 Msg
    Hub-->>Host: 自动广播 Pro 的发言
    Hub-->>Con: 自动广播 Pro 的发言 (作为反驳输入)
    Hub-->>Judge: 自动广播 Pro 的发言 (作为评分记录)

    Host->>Con: 点名反驳
    Con->>Hub: 输出反驳观点 Msg
    Hub-->>Host: 自动广播 Con 的发言
    Hub-->>Pro: 自动广播 Con 的发言
    Hub-->>Judge: 自动广播 Con 的发言

    Judge->>Hub: 输出最终裁决报告
```

---

## 3. 本章代码清单

| 脚本文件 | 演示重点 |
| :--- | :--- |
| [`01_msghub_broadcast.py`](01_msghub_broadcast.py) | 演示 `MsgHub` 异步上下文环境下的公告广播与成员全自动交叉消息同步 |
| [`02_debate_simulation.py`](02_debate_simulation.py) | 演示辩论赛拓扑：主持人开场控场、正反方交替交锋、裁判全知视角打分裁决 |
| [`03_dynamic_group_chat.py`](03_dynamic_group_chat.py) | 演示基于 `hub.add()` 与 `hub.delete()` 实现会议室专家动态进出与议程推进 |
