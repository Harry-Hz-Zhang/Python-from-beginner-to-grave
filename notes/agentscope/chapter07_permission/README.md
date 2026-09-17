# 第七章：系统级安全权限与人机协同 (Permission System & HITL)

## 1. 三层安全防护体系

AgentScope 2.0 构建了生产级智能体必须具备的“三层纵深防御网”：

```
[大模型生成工具调用]
       │
       ▼
1. 工具特定审查 (静态格式校验与参数约束)
       │
       ▼
2. 权限判定引擎 (PermissionEngine + 5大运行模式 + bypass_immune)
       │
       ▼
3. 工作空间沙箱 (即使判定失误，物理隔离阻断破坏扩散)
```

---

## 2. 权限系统核心组件契约

### 2.1 行为枚举：`PermissionBehavior`
* `ALLOW`：直接放行。
* `DENY`：拦截禁止。
* `ASK`：挂起等待人类审批（触发 `RequireUserConfirmEvent`）。
* `PASSTHROUGH`：本规则不裁定，流转至下一条规则。

### 2.2 裁决实体：`PermissionDecision`
* `behavior: PermissionBehavior`
* `message: str`
* `decision_reason: Optional[str]`
* **`bypass_immune: bool`（关键防穿透底线机制）**：
  - 专为 `behavior=ASK` 设计，标记格盘、清库、删权限等毁灭性指令；
  - 核心设计意图：**该人机确认请求绝不允许被任何 allow 规则静默放行**；
  - 跨模式行为：在全自动免审批模式（`BYPASS`）下依然强制阻断；在无人值守后台模式（`DONT_ASK`）下会被强制升级为 `DENY`，杜绝进程死锁或越权风险。

### 2.3 五大权限模式 (`PermissionMode`)
1. `DEFAULT`：严格模式（只读放行，写入/修改触发 ASK）。
2. `ACCEPT_EDITS`：自动放行沙箱内的文件编辑。
3. `EXPLORE`：只读探索（任何修改直接 DENY）。
4. `BYPASS`：完全自动化免审批（受 `bypass_immune` 约束）。
5. `DONT_ASK`：无人值守后台模式（凡需向人提问的 ASK 自动转为 DENY，防止进程永久挂起）。

---

## 3. 章节实战代码导读

见 `07_permission_hitl_lab.py`：
1. **多规则引擎判定**：实现只读与破坏性命令的分级管控。
2. **人机审批 (HITL) 与 Edit-and-Run 参数修改**：在放行前修正大模型生成的错误参数。
3. **五大模式对比与 `bypass_immune` 防穿透机制验证**。
