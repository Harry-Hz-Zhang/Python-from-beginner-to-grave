"""期末综合题领域模型：请求、计划、事件和 LangGraph 状态。"""

from __future__ import annotations

import operator
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_validator

Difficulty = Literal["easy", "normal"]
EventName = Literal["context", "tool", "token", "plan", "revision", "summary", "error"]


class AgentRequest(BaseModel):
    """HTTP 与服务层共用的请求模型。"""

    model_config = ConfigDict(extra="forbid")

    request_id: str | None = None
    session_id: str | None = None
    user_id: str
    advertiser_id: str
    user_input: str
    preferred_difficulty: Difficulty | None = None
    max_revisions: int = Field(default=1, ge=0, le=2)

    @field_validator("request_id", "session_id", "user_id", "advertiser_id", "user_input")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else value

    @field_validator("user_id", "advertiser_id", "user_input")
    @classmethod
    def non_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("value cannot be blank")
        return value


@dataclass(frozen=True, slots=True)
class PlanTask:
    """一次计划步骤。"""

    task_id: str
    instruction: str


@dataclass(frozen=True, slots=True)
class TaskResult:
    """一次工具/Agent 步骤的结果。"""

    task_id: str
    success: bool
    output: str | None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class AgentEvent:
    """可被 SSE 编码的过程事件。"""

    seq: int
    event: EventName
    data: dict[str, object]


@dataclass(frozen=True, slots=True)
class AgentResult:
    """服务层统一返回 envelope。"""

    request_id: str
    session_id: str
    success: bool
    summary: str | None
    difficulty: str
    events: tuple[AgentEvent, ...]
    error: str | None = None


class AgentState(TypedDict, total=False):
    """LangGraph 节点之间传递的状态。"""

    request: AgentRequest
    session_id: str
    history: list[dict[str, str]]
    context: str
    difficulty: str
    plan: list[PlanTask]
    cursor: int
    task_results: Annotated[list[TaskResult], operator.add]
    revision_count: int
    max_revisions: int
    next_action: str
    events: Annotated[list[AgentEvent], operator.add]
    summary: str | None
    error: str | None
