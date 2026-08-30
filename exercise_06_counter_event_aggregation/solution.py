from typing import Iterable, Counter, Mapping


def count_events(events: Iterable[str]) -> dict[str, int]:
    return dict(Counter(events))


def top_events(events: Iterable[str], limit: int = 3) -> list[tuple[str, int]]:
    if limit < 0:
        raise ValueError("limit must be non-negative")

    return sorted(Counter(events).items(), key=lambda item: (-item[1], item[0]))[:limit]


def merge_counts(*counts: Mapping[str, int]) -> dict[str, int]:
    merged: Counter[str] = Counter()
    for shard in counts:
        for name, count in shard.items():
            if count < 0:
                raise ValueError(f"negative count for {name}")
        merged.update(shard)
    return dict(merged)

