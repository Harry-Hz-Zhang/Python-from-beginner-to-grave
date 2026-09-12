"""题目 24：用 if/elif 选择 Agent 路由。

路由本质上是条件判断。本题先不用图框架，只练一个清晰的三路函数。

【必须定义】
``route(text: str) -> str``：长度为 0 返回 ``"empty"``，长度不超过 10 返回 ``"short"``，
其他情况返回 ``"long"``。text 必须是字符串，否则抛 ``TypeError``。
``route_many(texts: Iterable[str]) -> dict[str, int]``：统计三种路由分别出现了多少次。

建议按“先校验类型、再判断空字符串、最后判断长度”的顺序书写，这样边界条件最容易读懂和测试。

完成后可以把函数结果打印出来观察分支，但不需要连接模型或把路由改造成复杂的策略模式。

【必须掌握】``if/elif/else``、``len``、类型判断和显式异常。

【进阶扩展】升级为带置信度的路由：新增 ``route_detail(text) -> dict``，返回 route、score、reason；
新增 ``choose_route(texts, minimum_score=0.5)``，低于阈值统一进入 ``review``，并保持统计稳定排序。
【验收】增加评分边界、review 分支、中文长度、批量统计和非法阈值。至少 11 个断言。
"""

__all__: list[str] = []
