# -*- coding: utf-8 -*-
"""AgentScope 2.0 系统级权限引擎 (PermissionEngine) 与人机协同 (HITL) 实战。

本脚本演示：
1. PermissionEngine、PermissionRule 与 PermissionBehavior (ALLOW, DENY, ASK, PASSTHROUGH)。
2. PermissionDecision 的 bypass_immune 防穿透机制（极高危指令即使在 BYPASS 模式下也坚决拦截）。
3. 5 大 PermissionMode (DEFAULT, ACCEPT_EDITS, EXPLORE, BYPASS, DONT_ASK) 行为对比。
4. 人机协同中的 Edit-and-Run（人工修改大模型参数后放行执行）。
"""

from __future__ import annotations

import asyncio
import sys
from typing import Any

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.permission import (
    PermissionBehavior,
    PermissionDecision,
    PermissionMode,
)


class SecurePermissionEngine:
    """权限控制总控引擎实现。

    【输入数据格式 (Input Format)】:
    {
        "tool_name": "bash",
        "arguments": {"command": "rm -rf /"},
        "mode": PermissionMode.BYPASS
    }

    【数据演变步骤 (Transformation Pipeline)】:
    Step 1: 检查毁灭性黑名单 (rm -rf /, format, drop database)
            -> 若命中，直接产出 PermissionDecision(behavior=DENY, bypass_immune=True)
    Step 2: 若非毁灭性指令且处于 BYPASS 模式 -> 直接 ALLOW
    Step 3: 检查当前模式:
            - EXPLORE 模式下所有写入操作 -> DENY
            - DONT_ASK 模式下需要确认的操作 -> DENY (防止死锁)
            - DEFAULT 模式下写操作 -> ASK (触发人机交互)

    【输出数据格式 (Output Format)】:
    PermissionDecision(
        behavior=PermissionBehavior.DENY,
        message="禁止执行删根目录操作！",
        bypass_immune=True
    )
    """

    def __init__(self, mode: PermissionMode = PermissionMode.DEFAULT) -> None:
        self.mode = mode

    def evaluate(self, tool_name: str, arguments: dict[str, Any]) -> PermissionDecision:
        cmd = str(arguments.get("command", "")).lower()

        # 1. 毁灭性指令底线规则 (bypass_immune=True)
        catastrophic_keywords = ["rm -rf /", "mkfs", "drop database", "format c:"]
        if any(bad in cmd for bad in catastrophic_keywords):
            return PermissionDecision(
                behavior=PermissionBehavior.DENY,
                message=f"【底线安全拦截】检测到毁灭性指令: '{cmd}'，严禁执行！",
                decision_reason="catastrophic_command_blocked",
                bypass_immune=True,
            )

        # 2. 如果是 BYPASS 模式，放行非毁灭性指令
        if self.mode == PermissionMode.BYPASS:
            return PermissionDecision(
                behavior=PermissionBehavior.ALLOW,
                message="BYPASS 模式自动放行",
            )

        # 3. 只读探测 (EXPLORE 模式)
        if self.mode == PermissionMode.EXPLORE:
            if tool_name in ["write", "edit", "bash"]:
                return PermissionDecision(
                    behavior=PermissionBehavior.DENY,
                    message="EXPLORE 模式下禁止任何修改与执行操作",
                )
            return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="只读放行")

        # 4. 敏感修改操作在 DEFAULT 模式下需人工确认
        if tool_name in ["bash", "write"]:
            if self.mode == PermissionMode.DONT_ASK:
                return PermissionDecision(
                    behavior=PermissionBehavior.DENY,
                    message="DONT_ASK 无人值守模式下，敏感操作自动转为拒绝以防挂起",
                )
            return PermissionDecision(
                behavior=PermissionBehavior.ASK,
                message=f"请求执行敏感工具 '{tool_name}'，参数: {arguments}，需人工审批",
            )

        return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="常规放行")


async def simulate_human_in_the_loop_approval(
    decision: PermissionDecision,
    original_args: dict[str, Any],
) -> tuple[bool, dict[str, Any]]:
    """模拟人机协同审批与 Edit-and-Run 参数修正。"""
    print(f"  [HITL 触发] 人工审批挂起通知: {decision.message}")
    print(f"  [人工核查] 大模型生成的原始参数: {original_args}")

    fixed_args = dict(original_args)
    if "rm -rf /tmp/cache/*" in str(original_args.get("command")):
        fixed_args["command"] = "rm -rf ./temp_sandbox/cache/*"
        print(f"  [Edit-and-Run 介入] 人工已将危险路径修正为安全相对路径: {fixed_args['command']}")
        return True, fixed_args

    return True, original_args


async def main() -> None:
    print("=" * 70)
    print("[PERMISSION] 系统级权限控制 (PermissionEngine) 与人机协同 (HITL) 实战")
    print("=" * 70)

    # 场景 1: DEFAULT 模式下触发 ASK 与 Edit-and-Run 修正
    print("\n--- 场景 1: DEFAULT 严格模式下的 ASK 人机审批与参数修正 ---")
    engine = SecurePermissionEngine(mode=PermissionMode.DEFAULT)
    target_args = {"command": "rm -rf /tmp/cache/*"}
    decision = engine.evaluate(tool_name="bash", arguments=target_args)
    print(f"  引擎裁决: behavior={decision.behavior.value}, message={decision.message}")

    if decision.behavior == PermissionBehavior.ASK:
        approved, final_args = await simulate_human_in_the_loop_approval(decision, target_args)
        if approved:
            print(f"  [工具执行] 使用人工修正后的参数放行执行: {final_args}\n")

    # 场景 2: 毁灭性指令即使在 BYPASS 模式也被 bypass_immune 击穿拦截
    print("--- 场景 2: BYPASS 全自动化模式下的 bypass_immune 底线防护 ---")
    bypass_engine = SecurePermissionEngine(mode=PermissionMode.BYPASS)
    deadly_args = {"command": "rm -rf /"}
    bypass_decision = bypass_engine.evaluate(tool_name="bash", arguments=deadly_args)
    print(f"  高危指令: {deadly_args}")
    print(f"  引擎裁决: behavior={bypass_decision.behavior.value}")
    print(f"  原因说明: {bypass_decision.message}")
    print(f"  是否免疫绕过 (bypass_immune): {bypass_decision.bypass_immune}")

    # 场景 3: DONT_ASK 模式（无人值守后台自动化批处理）
    print("\n--- 场景 3: DONT_ASK 模式下敏感操作自动 DENY 防止死锁 ---")
    dont_ask_engine = SecurePermissionEngine(mode=PermissionMode.DONT_ASK)
    batch_args = {"command": "git reset --hard HEAD~1"}
    batch_decision = dont_ask_engine.evaluate(tool_name="bash", arguments=batch_args)
    print(f"  指令: {batch_args}")
    print(f"  引擎裁决: behavior={batch_decision.behavior.value} ({batch_decision.message})")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
