"""题目 25 参考答案：顺序计划与错误收集。"""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlanStep:
    name: str
    retries: int = 0


def run_plan(tasks: list[str], execute: Callable[[str], str]) -> list[str]:
    """按顺序执行任务，首个异常直接向外传播。"""

    return [execute(task) for task in tasks]


def run_plan_safe(
    tasks: list[str], execute: Callable[[str], str]
) -> tuple[list[str], list[str]]:
    """继续执行全部任务，分别返回成功结果和异常消息。"""

    values: list[str] = []
    errors: list[str] = []
    for task in tasks:
        try:
            values.append(execute(task))
        except Exception as error:
            errors.append(f"{type(error).__name__}: {error}")
    return values, errors


def run_plan_retry(steps: list[PlanStep], execute: Callable[[str], str]) -> dict[str, object]:
    """按步重试并汇总成功、失败与尝试次数。"""

    success: list[str] = []
    errors: list[str] = []
    attempts: dict[str, int] = {}
    for step in steps:
        if step.retries < 0:
            raise ValueError("retries must be non-negative")
        for attempt in range(step.retries + 1):
            attempts[step.name] = attempt + 1
            try:
                success.append(execute(step.name))
                break
            except Exception as error:  # noqa: BLE001
                if attempt == step.retries:
                    errors.append(f"{type(error).__name__}: {error}")
    return {"success": success, "errors": errors, "attempts": attempts}


def revise_plan(tasks: list[str], errors: list[str]) -> list[str]:
    """最小复盘策略：失败任务放回队尾一次。"""

    failed = {error.split(":", 1)[-1].strip() for error in errors}
    return tasks + [task for task in tasks if task in failed]


if __name__ == "__main__":
    def fake(task: str) -> str:
        if task == "bad":
            raise RuntimeError("failed")
        return task.upper()

    assert run_plan(["a", "b"], fake) == ["A", "B"]
    assert run_plan_safe(["a", "bad", "b"], fake) == (["A", "B"], ["RuntimeError: failed"])
