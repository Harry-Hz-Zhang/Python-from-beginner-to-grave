"""题目 50：能力匹配、稳定排序和一次 fallback 的模型路由。

只练路由主线，不加入熔断、预算和供应商 SDK。【必须定义】冻结 ``ModelSpec``、``RouteRequest``、
``ModelResponse``、``ModelClient``、``rank_models`` 和 ``ModelRouter.complete``。先过滤
required_capabilities 与 max_output_tokens。【必须掌握】再按 priority 降序、价格升序、名称升序；
一次请求中每个模型最多尝试一次，失败后按排序顺序 fallback，全部失败抛统一异常；usage
必须为非负整数并按 ``usage/1000*price`` 计算成本。【验收】至少测试能力/价格/上限过滤、tie-break、
成功、fallback、全失败和非法配置。
"""

__all__: list[str] = []

# 进阶验收：增加预算/延迟约束、熔断冷却、流式响应兼容、usage 归一化和路由决策解释字段。
