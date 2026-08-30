"""题目 06 参考答案：Counter 分片聚合与占比统计。"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping


def count_events(events: Iterable[str]) -> dict[str, int]:
    """返回每种事件的出现次数。"""

    return dict(Counter(events))


def top_events(events: Iterable[str], limit: int = 3) -> list[tuple[str, int]]:
    """按次数降序、名称升序返回前 limit 项。"""

    if limit < 0:
        raise ValueError("limit must be non-negative")
    return sorted(Counter(events).items(), key=lambda item: (-item[1], item[0]))[:limit]


def merge_counts(*counts: Mapping[str, int]) -> dict[str, int]:
    """合并多个 worker 分片，并拒绝负数计数。"""

    merged: Counter[str] = Counter()
    for shard in counts:
        for name, count in shard.items():
            if count < 0:
                raise ValueError(f"negative count for {name}")
        merged.update(shard)
    return dict(merged)


def event_percentages(events: Iterable[str]) -> dict[str, float]:
    """返回每种事件占比；空输入返回空字典。"""

    counts = Counter(events)
    total = sum(counts.values())
    return {} if total == 0 else {name: count / total for name, count in counts.items()}


def summarize(events: Iterable[str], limit: int = 3) -> dict[str, object]:
    """一次消费迭代器并生成计数、热门事件和占比。"""

    values = list(events)
    return {"counts": count_events(values), "top": top_events(values, limit), "percentages": event_percentages(values)}


if __name__ == "__main__":
    events = ["tool", "llm", "tool", "error", "llm"]
    assert count_events(events) == {"tool": 2, "llm": 2, "error": 1}
    assert top_events(events, 2) == [("llm", 2), ("tool", 2)]
    assert merge_counts({"tool": 1}, {"tool": 2, "llm": 1}) == {"tool": 3, "llm": 1}
    assert event_percentages([]) == {}
    report = summarize(iter(events))
    assert report["counts"] == count_events(events)
