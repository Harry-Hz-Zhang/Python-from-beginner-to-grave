"""题目 48 参考答案：可注入 fake 的异步评测器。"""

from __future__ import annotations

import asyncio
import statistics
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class EvalCase:
    case_id: str
    prompt: str
    expected: str
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class EvalResult:
    case_id: str
    output: str | None
    passed: bool
    score: float
    error: str | None
    latency_seconds: float
    attempts: int


@dataclass(frozen=True, slots=True)
class EvalReport:
    results: tuple[EvalResult, ...]
    pass_rate: float
    mean_score: float
    error_rate: float
    p95_latency_seconds: float


class AsyncModel(Protocol):
    async def generate(self, prompt: str) -> str: ...


def exact_match(case: EvalCase, output: str) -> float:
    return float(" ".join(case.expected.casefold().split()) == " ".join(output.casefold().split()))


def _p95(values: Sequence[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = (len(ordered) - 1) * 0.95
    lo = int(rank)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


async def evaluate(
    cases: Sequence[EvalCase],
    model: AsyncModel,
    judge: Callable[[EvalCase, str], float] = exact_match,
    *,
    concurrency: int = 4,
    retries: int = 0,
    pass_threshold: float = 1.0,
    clock: Callable[[], float] = time.perf_counter,
) -> EvalReport:
    if concurrency <= 0 or retries < 0 or not 0 <= pass_threshold <= 1:
        raise ValueError("invalid evaluation options")
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("case_id must be unique")
    semaphore = asyncio.Semaphore(concurrency)

    async def one(case: EvalCase) -> EvalResult:
        async with semaphore:
            start = clock()
            attempts = 0
            output: str | None = None
            error: str | None = None
            for _ in range(retries + 1):
                attempts += 1
                try:
                    output = await model.generate(case.prompt)
                    break
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    error = type(exc).__name__
            latency = clock() - start
            if output is None:
                return EvalResult(case.case_id, None, False, 0.0, error, latency, attempts)
            try:
                score = float(judge(case, output))
                if not 0 <= score <= 1:
                    raise ValueError("judge score out of range")
            except Exception as exc:
                return EvalResult(case.case_id, output, False, 0.0, type(exc).__name__, latency, attempts)
            return EvalResult(case.case_id, output, score >= pass_threshold, score, None, latency, attempts)

    tasks = [asyncio.create_task(one(case)) for case in cases]
    try:
        results = tuple(await asyncio.gather(*tasks))
    except asyncio.CancelledError:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    total = len(results)
    errors = sum(result.error is not None for result in results)
    return EvalReport(
        results,
        sum(r.passed for r in results) / total if total else 0.0,
        statistics.fmean([r.score for r in results]) if results else 0.0,
        errors / total if total else 0.0,
        _p95([r.latency_seconds for r in results]),
    )


def report_dict(report: EvalReport) -> dict[str, object]:
    """导出可序列化评测报告，便于 CI 保存 artifact。"""

    return {"results": [asdict(result) for result in report.results], "pass_rate": report.pass_rate, "mean_score": report.mean_score, "error_rate": report.error_rate, "p95_latency_seconds": report.p95_latency_seconds}


if __name__ == "__main__":

    class Fake:
        async def generate(self, prompt: str) -> str:
            return prompt

    assert asyncio.run(evaluate([EvalCase("1", "ok", "ok")], Fake())).pass_rate == 1
