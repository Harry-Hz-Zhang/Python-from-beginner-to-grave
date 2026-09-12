"""题目 45：异步函数耗时统计。

只练串行 ``await``、可注入单调时钟和统计计算。【必须定义】冻结 ``BenchmarkResult``（samples、
minimum、maximum、mean、p95）、``async benchmark(fn, iterations=10, warmup=1, *, clock=None)``
和 ``compare(baseline, candidate, max_regression=0.1)``。【必须掌握】warmup 不计入样本；每次调用
严格一次 await；样本用同一时钟相减；p95 使用位置 ``(n-1)*0.95`` 的线性插值；异常和
取消原样传播。【验收】至少测试 fake clock、1/2/20 样本、串行性、warmup、非法参数和回归阈值。
不要使用真实 sleep 作为精确断言依据，也不要并发执行被测函数。
"""

__all__: list[str] = []

# 进阶验收：增加吞吐量、标准差、暖机异常、预算超时和 JSON 报告导出；时钟仍必须可注入。
