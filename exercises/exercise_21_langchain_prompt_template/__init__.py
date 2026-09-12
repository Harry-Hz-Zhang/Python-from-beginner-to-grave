"""题目 21：用 LangChain 模板生成一句提示词。

本题只认识 ``PromptTemplate``，不调用模型、不解析 JSON，也不使用 Runnable 链。把可变的用户问题
填入固定模板，是 Agent 程序最常见的第一步。

【必须定义】
``build_prompt(question: str) -> str``：使用 ``PromptTemplate.from_template("请用一句话回答：{question}")``
生成提示词；question 去掉首尾空白，空字符串抛 ``ValueError``。
``build_prompts(questions: Iterable[str]) -> list[str]``：按输入顺序复用 build_prompt，遇到非法问题时传播异常。

【必须掌握】``PromptTemplate``、模板变量、``format``、字符串校验和第三方库的最小调用。

【进阶扩展】使用 LangChain Runnable 模板：新增 ``build_chain(prefix="请用一句话回答")``，返回可 ``invoke`` 的 Runnable；
支持 ``build_prompts`` 批量输入、变量缺失时抛出清晰异常，并用 ``RunnableLambda`` 记录清理后的问题。
【验收】增加 chain.invoke、批量顺序、变量缺失、空白校验和中文。至少 10 个断言。
"""

__all__: list[str] = []

# ============================================================================
# LangChain 入门（本题实际使用 langchain_core）
# ============================================================================
# LangChain 把提示词和普通函数包装成可组合的 Runnable；本题不调用真实模型。
#
#     from langchain_core.prompts import PromptTemplate
#     from langchain_core.runnables import RunnableLambda
#
#     prompt = PromptTemplate.from_template("请用一句话回答：{question}")
#     text = prompt.format(question="什么是 Path？")
#     chain = RunnableLambda(lambda value: value.strip()) | prompt
#     output = chain.invoke({"question": " hello "})
#
# - ``PromptTemplate.from_template(template)``：``{question}`` 是变量；缺变量时 format/invoke 抛错。
# - ``format(**kwargs)`` 返回字符串；``invoke(mapping)`` 返回 PromptValue（可 ``to_string()``）。
# - ``RunnableLambda(fn)`` 把普通函数变成 Runnable，``a | b`` 按顺序串联步骤。
# - ``chain.invoke(value)`` 执行一次，``chain.batch(values)`` 批量执行且保持输入顺序。
# - 真实模型适配通常来自 ``langchain-openai``，但本题用 fake，不能把 API key 写进测试。
