"""题目 23：用 LangGraph 连接两个简单节点。

只练一个线性图：节点一把输入转大写，节点二添加前缀。不加入 checkpoint、循环或外部服务。

【必须定义】
``run_graph(text: str) -> str``：使用 ``StateGraph`` 定义 ``upper`` 和 ``prefix`` 两个节点，
按 ``START -> upper -> prefix -> END`` 执行，返回 ``"result:<大写文本>"``。
``run_many(texts: Iterable[str]) -> list[str]``：按输入顺序调用 run_graph。

建议先画出四个节点，再分别实现两个只接收 state、返回字典的函数；图的其余代码只是把节点连起来。

【必须掌握】``TypedDict``、节点函数、``StateGraph``、``START/END`` 和 ``compile().invoke``。

【进阶扩展】将图编译结果缓存为模块级单例，新增 ``trace_graph(text)`` 返回每个节点的状态快照；
增加 ``validate_state``，拒绝缺少 text/result 的初始状态，并保证节点异常不会吞掉。
【验收】增加状态快照、编译复用、输入校验、中文和批量顺序。至少 10 个断言。
"""

__all__: list[str] = []

# ============================================================================
# LangGraph 入门（有状态工作流图）
# ============================================================================
#
#     from typing import TypedDict
#     from langgraph.graph import START, END, StateGraph
#
#     class State(TypedDict):
#         text: str
#
#     graph = StateGraph(State)
#     graph.add_node("upper", lambda state: {"text": state["text"].upper()})
#     graph.add_edge(START, "upper")
#     graph.add_edge("upper", END)
#     app = graph.compile()
#     result = app.invoke({"text": "hello"})
#
# - ``StateGraph(StateType)`` 声明节点共享的状态结构；节点接收 state，返回要合并的字段。
# - ``add_node(name, action)`` 注册节点；name 必须唯一，action 可以是同步/异步函数。
# - ``add_edge(from_node, to_node)`` 添加固定边；START/END 是入口和出口哨兵。
# - ``add_conditional_edges(node, router, mapping)`` 根据 router 返回值选择分支。
# - ``compile()`` 校验并生成可执行图，建议缓存编译结果；``invoke`` 执行一次，
#   异步流程使用 ``ainvoke``/``astream``。本题只练线性图，不需要 checkpoint。
