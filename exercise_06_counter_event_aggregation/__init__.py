"""题目 06：使用 Counter 统计 Agent 事件类型。

日志分析首先需要一个简单计数器。本题只练标准库 ``collections.Counter``，不启动子进程，
不处理 pickle 或分布式聚合。

【必须定义】
1. ``count_events(events: Iterable[str]) -> dict[str, int]``：统计每种事件出现的次数，返回普通字典。
2. ``top_events(events: Iterable[str], limit: int = 3) -> list[tuple[str, int]]``：按次数降序、
   名称升序返回前 limit 项；limit 小于 0 抛 ``ValueError``。

建议先在交互环境尝试 ``Counter(["tool", "tool", "llm"])``，观察结果后再用 ``dict(...)`` 转换。
不要自己维护多层循环，也不要为了并行统计引入进程池。

【必须掌握】``Counter``、可迭代对象、``dict`` 转换。

【进阶扩展】新增两个线上日志常用操作：
3. ``merge_counts(*counts) -> dict[str, int]``：合并多个分片计数，拒绝负数计数。
4. ``event_percentages(events) -> dict[str, float]``：返回每类事件占比，空输入返回空字典；结果总和允许浮点误差。
计数输入要支持一次性迭代器，不能重复消费调用方数据。

【必须掌握】``Counter.update``、分片聚合、浮点除法和确定性排序。

【验收】除基础场景外，增加多分片合并、负数校验、占比精度、空输入和生成器输入。至少 12 个断言。
"""

__all__: list[str] = []
