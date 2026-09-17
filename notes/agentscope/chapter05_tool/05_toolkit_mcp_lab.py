# -*- coding: utf-8 -*-
"""AgentScope 2.0 现代工具系统 (Toolkit, ToolBase, FunctionTool, Built-in Tasks) 实战。

本脚本演示：
1. 继承 ToolBase 并通过 Pydantic ParamsBase 声明入参校验的自定义工具。
2. 使用 FunctionTool 将任意 Python 函数秒级转译为大模型可用工具。
3. 联动 TaskCreate / TaskUpdate 实现长链路任务的自主状态机跟踪。
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any
from pydantic import BaseModel, Field

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from agentscope.message import TextBlock
from agentscope.permission import PermissionContext, PermissionDecision, PermissionBehavior
from agentscope.state import AgentState
from agentscope.tool import (
    FunctionTool,
    TaskCreate,
    TaskList,
    ToolBase,
    Toolkit,
    ToolChunk,
)


class DatabaseQueryParams(BaseModel):
    """数据库查询入参规范。"""
    query_sql: str = Field(description="待执行的安全只读 SQL 语句 (只支持 SELECT)")
    limit: int = Field(default=10, description="最大返回记录数，防止数据溢出")


class DatabaseQueryTool(ToolBase):
    """企业级安全只读数据库工具。

    【输入数据格式 (Input Format)】:
    {
        "query_sql": "SELECT user_id, order_amount FROM orders WHERE status = 'PAID'",
        "limit": 5
    }

    【数据演变步骤 (Transformation)】:
    Step 1: 静态安全审计 -> 检查 query_sql 是否包含 DROP, DELETE, ALTER 等高危指令
    Step 2: 若有注入风险 -> 拦截并返回安全警报
    Step 3: 安全通过 -> 模拟执行数据库检索，返回 JSON 字符串

    【输出数据格式 (Output Format)】:
    ToolChunk(
        content=[TextBlock(type="text", text="[{\"user_id\": 101, \"order_amount\": 299.0}]")]
    )
    """

    def __init__(self) -> None:
        super().__init__()
        self.name = "safe_sql_query"
        self.description = "执行只读 SQL 查询，获取业务报表数据"
        self.input_schema = DatabaseQueryParams.model_json_schema()

    async def check_permissions(self, *_args: Any, **_kwargs: Any) -> PermissionDecision:
        return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="SQL query allowed")

    async def call(self, query_sql: str, limit: int = 10, **kwargs: Any) -> ToolChunk:
        forbidden_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "TRUNCATE", "ALTER"]
        if any(keyword in query_sql.upper() for keyword in forbidden_keywords):
            return ToolChunk(
                content=[
                    TextBlock(
                        type="text",
                        text="【安全拦截】只允许执行只读 SELECT 查询，检测到破坏性关键词！",
                    )
                ]
            )

        mock_data = [
            {"user_id": 101, "order_amount": 299.0, "status": "PAID"},
            {"user_id": 102, "order_amount": 89.5, "status": "PAID"},
        ][:limit]

        return ToolChunk(
            content=[
                TextBlock(
                    type="text",
                    text=json.dumps(mock_data, ensure_ascii=False),
                )
            ]
        )


def calculate_tax(amount: float, tax_rate: float = 0.06) -> str:
    """计算含税总额的普通 Python 函数。

    Args:
        amount: 原始金额 (如销售额)
        tax_rate: 税率，默认为 6%
    """
    tax = amount * tax_rate
    total = amount + tax
    return f"税前金额: {amount:.2f} 元, 税额 ({tax_rate*100}%): {tax:.2f} 元, 合计: {total:.2f} 元"


async def main() -> None:
    print("=" * 70)
    print("[TOOL] AgentScope 2.0 现代工具生态 (Toolkit & Built-in Tasks) 实战")
    print("=" * 70)

    # 1. 组装现代工具箱 (Toolkit)
    toolkit = Toolkit()

    db_tool = DatabaseQueryTool()
    await toolkit.add_tool(db_tool)

    tax_tool = FunctionTool(
        func=calculate_tax,
        name="calculate_tax",
        description="计算指定金额的含税总额",
        permission=PermissionDecision(behavior=PermissionBehavior.ALLOW, message="Tax calculation allowed"),
    )
    await toolkit.add_tool(tax_tool)

    task_create = TaskCreate()
    task_list = TaskList()
    await toolkit.add_tool(task_create)
    await toolkit.add_tool(task_list)

    schemas = await toolkit.get_tool_schemas()
    print(f"[工具挂载完成] Toolkit 当前包含工具数量: {len(schemas)}")
    for s in schemas:
        fn = s.get("function", {})
        print(f"  - 工具名称: {fn.get('name', ''):<20} 描述: {fn.get('description', '')}")

    # 2. 模拟工具调用执行
    print("\n" + "-" * 70)
    print("[测试 1: safe_sql_query 工具正常执行]")
    res_db = await db_tool.call(query_sql="SELECT user_id, order_amount FROM orders", limit=2)
    print(f"  输出: {res_db.content[0].text}")

    print("\n[测试 2: safe_sql_query 触发安全拦截]")
    res_blocked = await db_tool.call(query_sql="DROP TABLE users;", limit=10)
    print(f"  输出: {res_blocked.content[0].text}")

    # 3. 测试 Task 规划工具联动
    print("\n[测试 3: 智能体自主任务清单调度 (结合 AgentState)]")
    agent_state = AgentState()
    create_res = await task_create.call(_agent_state=agent_state, subject="分析第三季度财报", description="先导出数据再计算税额")
    print(f"  创建任务返回: {create_res.content[0].text}")

    list_res = await task_list.call(_agent_state=agent_state)
    print(f"  当前任务清单: {list_res.content[0].text}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
