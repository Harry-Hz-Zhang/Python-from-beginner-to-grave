"""题目 45 参考答案。"""

from __future__ import annotations

import asyncio
import math
import statistics
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    samples: tuple[float, ...]
    minimum: float
    maximum: float
    mean: float
    p95: float


def _p95(samples: tuple[float, ...]) -> float:
    ordered = sorted(samples)
    rank = (len(ordered) - 1) * 0.95
    lo = int(rank)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


async def benchmark(
    fn: Callable[[], Awaitable[object]],
    iterations: int = 10,
    warmup: int = 1,
    *,
    clock: Callable[[], float] | None = None,
) -> BenchmarkResult:
    if iterations <= 0 or warmup < 0:
        raise ValueError("invalid iterations/warmup")
    now = clock or time.perf_counter
    for _ in range(warmup):
        await fn()
    samples: list[float] = []
    for _ in range(iterations):
        start = now()
        await fn()
        elapsed = now() - start
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("clock must be monotonic and finite")
        samples.append(elapsed)
    values = tuple(samples)
    return BenchmarkResult(values, min(values), max(values), statistics.fmean(values), _p95(values))


def compare(baseline: BenchmarkResult, candidate: BenchmarkResult, max_regression: float = 0.1) -> bool:
    if not baseline.samples or not candidate.samples or baseline.mean <= 0 or max_regression < 0:
        raise ValueError("invalid benchmark result or threshold")
    return candidate.mean <= baseline.mean * (1 + max_regression)


def result_dict(result: BenchmarkResult) -> dict[str, object]:
    """导出 JSON 友好的基准结果。"""

    return {"samples": list(result.samples), "minimum": result.minimum, "maximum": result.maximum, "mean": result.mean, "p95": result.p95}


if __name__ == "__main__":

    async def noop() -> None:
        await asyncio.sleep(0)

    result = asyncio.run(benchmark(noop, 1, 0))
    assert result.samples
