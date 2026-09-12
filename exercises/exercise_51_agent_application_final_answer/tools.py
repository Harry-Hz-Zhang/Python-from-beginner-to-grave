"""广告诊断工具：用 AgentScope Toolkit 暴露稳定、可测试的 tool schema。"""

from __future__ import annotations

import json
from collections.abc import Mapping
from copy import deepcopy

from agentscope.message import TextBlock
from agentscope.tool import Toolkit, ToolResponse


def _response(value: object) -> ToolResponse:
    return ToolResponse(content=[TextBlock(type="text", text=json.dumps(value, ensure_ascii=False, sort_keys=True))])


def build_toolkit(account_data: Mapping[str, Mapping[str, object]]) -> Toolkit:
    """构造隔离的 Toolkit；每个 runner 可拥有自己的工具快照。"""

    snapshot = deepcopy(dict(account_data))
    toolkit = Toolkit()

    def query_account(advertiser_id: str) -> ToolResponse:
        """查询广告账户的确定性指标。

        Args:
            advertiser_id (str): 广告主 ID。
        """

        if not isinstance(advertiser_id, str) or not advertiser_id.strip():
            return _response({"ok": False, "error": "invalid advertiser_id"})
        account = snapshot.get(advertiser_id)
        return _response({"ok": True, "advertiser_id": advertiser_id, "metrics": deepcopy(account or {})})

    def recommend_action(issue: str) -> ToolResponse:
        """根据诊断问题给出一个安全的下一步建议。

        Args:
            issue (str): 诊断问题描述。
        """

        if not isinstance(issue, str) or not issue.strip():
            return _response({"ok": False, "error": "invalid issue"})
        return _response({"ok": True, "action": f"优先检查：{issue.strip()}"})

    toolkit.register_tool_function(query_account)
    toolkit.register_tool_function(recommend_action)
    return toolkit


def decode_tool_response(response: ToolResponse) -> str:
    """提取 AgentScope ToolResponse 的首个文本块。"""

    if not response.content:
        raise ValueError("tool response has no content")
    block = response.content[0]
    return str(block.get("text", ""))
