"""题目 24 参考答案：三路路由与批量统计。"""

from collections import Counter
from collections.abc import Iterable


def route(text: str) -> str:
    """根据文本长度返回一个稳定的路由名。"""

    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if len(text) == 0:
        return "empty"
    if len(text) <= 10:
        return "short"
    return "long"


def route_many(texts: Iterable[str]) -> dict[str, int]:
    """统计批量输入的路由分布。"""

    return dict(Counter(route(text) for text in texts))


def route_detail(text: str) -> dict[str, object]:
    """返回路由、置信度和可解释原因。"""

    selected = route(text)
    score = 1.0 if selected == "empty" else min(1.0, len(text) / 10)
    return {"route": selected, "score": score, "reason": f"length={len(text)}"}


def choose_route(text: str, minimum_score: float = 0.5) -> str:
    if not 0 <= minimum_score <= 1:
        raise ValueError("minimum_score must be between 0 and 1")
    detail = route_detail(text)
    return str(detail["route"]) if detail["score"] >= minimum_score else "review"


def route_counts(texts: Iterable[str], minimum_score: float = 0.5) -> dict[str, int]:
    """按评分阈值统计最终路由。"""

    return dict(Counter(choose_route(text, minimum_score) for text in texts))


def explain_routes(texts: Iterable[str]) -> list[dict[str, object]]:
    """批量返回可解释路由详情。"""

    return [route_detail(text) for text in texts]


if __name__ == "__main__":
    assert route_many(["", "a", "01234567890"]) == {"empty": 1, "short": 1, "long": 1}
    assert route("1234567890") == "short"
    assert route("12345678901") == "long"
    try:
        route(1)  # type: ignore[arg-type]
    except TypeError:
        pass
    else:
        raise AssertionError("non-string input should fail")
