"""题目 48：确定性的异步 LLM 评测。

只练 fake 模型、judge、并发上限和结果汇总。【必须定义】``EvalCase``、``EvalResult``、
``EvalReport``、``AsyncModel``、``exact_match`` 和 ``async evaluate``。每例最多
retries+1 次模型调用，只重试模型异常。【必须掌握】结果按输入顺序返回，单例失败不取消其他例子；
judge 分数必须在 0–1；计算 pass_rate、mean_score、error_rate、p95 延迟。支持注入
clock，不依赖真实模型/网络。【验收】至少测试顺序、并发上限、重试、judge 错误、空输入和取消。
模型异常的结果只记录异常类型，不回显 prompt；整个评测被取消时必须清理创建的任务。
"""

__all__: list[str] = []

# 进阶验收：增加分组指标、置信区间、基线 diff、并发预算和可复现随机种子；报告可序列化。
