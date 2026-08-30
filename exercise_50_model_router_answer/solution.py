"""题目 50 参考答案：能力匹配和一次 fallback。"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ModelSpec:
    name: str
    capabilities: frozenset[str]
    cost_per_1k_tokens: float
    priority: int = 0
    max_output_tokens: int = 4096

    def __post_init__(self) -> None:
        if not self.name.strip() or self.cost_per_1k_tokens < 0 or self.max_output_tokens <= 0:
            raise ValueError("invalid model spec")


@dataclass(frozen=True, slots=True)
class RouteRequest:
    prompt: str
    required_capabilities: frozenset[str] = field(default_factory=frozenset)
    max_cost_per_1k_tokens: float | None = None
    max_output_tokens: int = 1024

    def __post_init__(self) -> None:
        if not self.prompt.strip() or self.max_output_tokens <= 0:
            raise ValueError("invalid request")
        if self.max_cost_per_1k_tokens is not None and self.max_cost_per_1k_tokens < 0:
            raise ValueError("invalid max cost")


@dataclass(frozen=True, slots=True)
class ModelResponse:
    model: str
    text: str
    usage_tokens: int
    cost: float
    attempts: int


class ModelClient(Protocol):
    async def complete(self, prompt: str, max_output_tokens: int) -> tuple[str, int]: ...


def rank_models(models: Sequence[ModelSpec], request: RouteRequest) -> tuple[ModelSpec, ...]:
    selected = [
        m
        for m in models
        if request.required_capabilities <= m.capabilities
        and m.max_output_tokens >= request.max_output_tokens
        and (request.max_cost_per_1k_tokens is None or m.cost_per_1k_tokens <= request.max_cost_per_1k_tokens)
    ]
    return tuple(sorted(selected, key=lambda m: (-m.priority, m.cost_per_1k_tokens, m.name)))


def estimate_cost(model: ModelSpec, usage_tokens: int) -> float:
    """按统一的每千 token 价格估算成本。"""

    if usage_tokens < 0:
        raise ValueError("usage_tokens must be non-negative")
    return usage_tokens / 1000 * model.cost_per_1k_tokens


class ModelUnavailableError(RuntimeError):
    pass


class ModelRouter:
    def __init__(self, models: Sequence[ModelSpec], clients: Mapping[str, ModelClient]) -> None:
        if len({m.name for m in models}) != len(models):
            raise ValueError("duplicate model name")
        if any(m.name not in clients for m in models):
            raise ValueError("missing model client")
        self.models, self.clients = tuple(models), dict(clients)

    async def complete(self, request: RouteRequest) -> ModelResponse:
        failures = 0
        for model in rank_models(self.models, request):
            try:
                text, usage = await self.clients[model.name].complete(request.prompt, request.max_output_tokens)
                if isinstance(usage, bool) or not isinstance(usage, int) or usage < 0:
                    raise ValueError("invalid usage")
                return ModelResponse(model.name, text, usage, usage / 1000 * model.cost_per_1k_tokens, failures + 1)
            except asyncio.CancelledError:
                raise
            except Exception:
                failures += 1
        raise ModelUnavailableError("all candidate models failed")


if __name__ == "__main__":

    class Fake:
        async def complete(self, prompt: str, max_output_tokens: int) -> tuple[str, int]:
            return "ok", 10

    result = asyncio.run(ModelRouter([ModelSpec("m", frozenset(), 1)], {"m": Fake()}).complete(RouteRequest("hi")))
    assert result.text == "ok"
