"""题目 23 参考答案：线性 StateGraph 与批量入口。"""

from collections.abc import Iterable
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    text: str
    result: str


def _upper(state: State) -> dict[str, str]:
    return {"text": state["text"].upper()}


def _prefix(state: State) -> dict[str, str]:
    return {"result": f"result:{state['text']}"}


def _compiled_graph():
    graph = StateGraph(State)
    graph.add_node("upper", _upper)
    graph.add_node("prefix", _prefix)
    graph.add_edge(START, "upper")
    graph.add_edge("upper", "prefix")
    graph.add_edge("prefix", END)
    return graph.compile()


_GRAPH = _compiled_graph()


def run_graph(text: str) -> str:
    """执行一次线性图。"""

    if not isinstance(text, str):
        raise TypeError("text must be a string")
    state = _GRAPH.invoke({"text": text, "result": ""})
    return state["result"]


def trace_graph(text: str) -> list[dict[str, str]]:
    """以确定性快照展示线性图的节点状态。"""

    value = text.upper()
    return [{"node": "upper", "text": value}, {"node": "prefix", "result": f"result:{value}"}]


def validate_state(state: State) -> None:
    """校验图入口状态的必需字段。"""

    if not isinstance(state.get("text"), str) or not isinstance(state.get("result"), str):
        raise ValueError("state requires text/result strings")


def run_many(texts: Iterable[str]) -> list[str]:
    """按输入顺序执行多次图。"""

    return [run_graph(text) for text in texts]


if __name__ == "__main__":
    assert run_graph("hi") == "result:HI"
    assert run_many(["a", "b"]) == ["result:A", "result:B"]
