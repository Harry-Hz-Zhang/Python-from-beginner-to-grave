from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping


def count_events(events: Iterable[str]) -> dict[str, int]:
    """统计事件序列中各类事件的出现频次，返回标准原生字典。
    
    【核心机制】：
    利用标准库 collections.Counter（底层为基于哈希表的快速计数器）：
    - 遍历 events 序列并维护内部字典计数，时间复杂度为 O(N)；
    - 最终通过 dict(Counter(...)) 将专有 Counter 对象降级转换为纯粹的 Python 基础字典，
      便于下游序列化（如 JSON/YAML 导出）或符合通用数据接口契约。
    """
    return dict(Counter(events))


def top_events(events: Iterable[str], limit: int = 3) -> list[tuple[str, int]]:
    """按频次降序、事件名称字母升序返回前 limit 项热门事件。
    
    【确定性排序算法设计】：
    在分布式日志和指标聚合中，经常出现“频次相同”的情况。若单纯依靠 Counter.most_common(k)，
    不同 Python 运行期或不同分片间的元素相对顺序可能不一致，破坏了幂等性。
    本函数采用复合排序键：
    `key=lambda item: (-item[1], item[0])`
    - 第一优先级 `-item[1]`：负号实现频次从大到小的降序排序；
    - 第二优先级 `item[0]`：在频次并列时，依据事件名称的字典序进行升序排列，保证每次统计输出 100% 确定。
    """
    if limit < 0:
        raise ValueError("limit must be non-negative")
    return sorted(Counter(events).items(), key=lambda item: (-item[1], item[0]))[:limit]


def merge_counts(*counts: Mapping[str, int]) -> dict[str, int]:
    """合并来自多个分布式 Worker 或日志分片的统计结果，严格防御非法负数计数。
    
    【工程防御】：
    1. 在分布式数据清洗中，脏数据可能传入负计数（如 `-5`），这在频次聚合语义下是非法且危险的；
    2. 遍历每个分片，若发现 count < 0 立即抛出 ValueError 阻断脏数据污染；
    3. 校验通过后调用 `merged.update(shard)` 借助 C 底层优化完成高效累加。
    """
    merged: Counter[str] = Counter()
    for shard in counts:
        for name, count in shard.items():
            if count < 0:
                raise ValueError(f"negative count for {name}")
        merged.update(shard)
    return dict(merged)


def event_percentages(events: Iterable[str]) -> dict[str, float]:
    """计算各类事件在总体事件流中的百分比占比，空输入安全返回空字典。
    
    【精度与除零防御】：
    1. 首先计算事件总数 `total = sum(counts.values())`；
    2. 当输入为空（total == 0）时，直接返回空字典 `{}`，避免除零异常（ZeroDivisionError）；
    3. 非空时计算浮点比率 `count / total`。
    """
    counts = Counter(events)
    total = sum(counts.values())
    return {} if total == 0 else {name: count / total for name, count in counts.items()}


def summarize(events: Iterable[str], limit: int = 3) -> dict[str, object]:
    """一站式事件概览分析，支持一次性生成器（Generator）输入。
    
    【生成器防重复消费】：
    如果调用方传入的是一个流式生成器 `iter(...)` 或文件句柄，直接多次传给各个函数会导致生成器
    在第一个函数消费完毕后变为空。通过在入口处执行 `values = list(events)` 将其一次性物化到内存，
    再并行分发给各分析函数，保障了对任意可迭代对象的稳健支持。
    """
    values = list(events)
    return {
        "counts": count_events(values),
        "top": top_events(values, limit),
        "percentages": event_percentages(values),
    }


if __name__ == "__main__":
    # 模块自测断言（契约、边界、负数防御与生成器支持）
    sample_events = ["tool", "llm", "tool", "error", "llm"]

    # 1. 基础频次统计
    assert count_events(sample_events) == {"tool": 2, "llm": 2, "error": 1}

    # 2. 复合排序：tool 和 llm 都是 2 次，按字典序 llm 排在 tool 前面
    assert top_events(sample_events, limit=2) == [("llm", 2), ("tool", 2)]
    assert top_events(sample_events, limit=0) == []

    # 3. 负 limit 校验
    try:
        top_events(sample_events, limit=-1)
        raise AssertionError("Should raise ValueError for negative limit")
    except ValueError:
        pass

    # 4. 分片合并与负数防御
    assert merge_counts({"tool": 1}, {"tool": 2, "llm": 1}) == {"tool": 3, "llm": 1}
    try:
        merge_counts({"tool": -1})
        raise AssertionError("Should reject negative counts")
    except ValueError:
        pass

    # 5. 占比统计与空输入防御
    assert event_percentages([]) == {}
    pcts = event_percentages(["a", "a", "b", "b"])
    assert pcts["a"] == 0.5 and pcts["b"] == 0.5

    # 6. 一次性生成器输入支持
    generator_input = (x for x in ["llm", "tool", "llm"])
    report = summarize(generator_input, limit=1)
    assert report["counts"] == {"llm": 2, "tool": 1}
    assert report["top"] == [("llm", 2)]

    print("Exercise 06 verified successfully!")

