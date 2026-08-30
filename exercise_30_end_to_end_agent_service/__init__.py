"""题目 30：串起一个最小 fake Agent 流程。

这是入门阶段的收尾题：接收问题、调用 fake LLM、整理结果。不接 FastAPI、LangGraph、数据库或真实模型。

【必须定义】
``run_agent(question: str, llm: Callable[[str], str]) -> str``：校验 question 非空，调用 ``llm(question)``，
返回 ``"answer: <模型结果>"``；llm 异常直接传播。
``run_agent_batch(questions: Iterable[str], llm: Callable[[str], str]) -> list[str]``：按顺序复用 run_agent。

建议先写一个 ``lambda text: text.upper()`` 的 fake LLM，确认输入校验和输出拼接后，再测试异常情况。

这道题只是把前面学过的函数调用串起来，故意不引入框架；完成后再去做 31-45 的工程选修题。

【必须掌握】函数参数、输入校验、字符串格式化和简单调用链。

【进阶扩展】拆出 ``AgentRequest/AgentResponse`` dataclass 与 ``AgentService``：生成 request_id、注入 clock、缓存重复请求，
并把 LLM 异常转换为 ``{"success": False, "error": ...}``；批量调用可选并发上限但保持顺序。
【验收】增加 request_id 稳定性、缓存命中、错误 envelope、并发上限、取消和中文。至少 14 个断言。
"""

__all__: list[str] = []
