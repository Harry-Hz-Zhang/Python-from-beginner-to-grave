"""题目 30 参考答案：fake LLM 的批量调用链。"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from uuid import uuid4


def _clean_question(question: str) -> str:
    value = question.strip()
    if not value:
        raise ValueError("question cannot be blank")
    return value


def run_agent(question: str, llm: Callable[[str], str]) -> str:
    """校验问题、调用 fake LLM 并统一结果格式。"""

    return f"answer: {llm(_clean_question(question))}"


def run_agent_batch(
    questions: Iterable[str], llm: Callable[[str], str]
) -> list[str]:
    """按输入顺序执行多条问题。"""

    return [run_agent(question, llm) for question in questions]


@dataclass(frozen=True, slots=True)
class AgentResponse:
    request_id: str
    success: bool
    answer: str | None = None
    error: str | None = None


class AgentService:
    """带 request_id 与重复请求缓存的最小服务层。"""

    def __init__(self, llm: Callable[[str], str]) -> None:
        self.llm = llm
        self._cache: dict[str, AgentResponse] = {}

    def run(self, request_id: str, question: str) -> AgentResponse:
        if request_id in self._cache:
            return self._cache[request_id]
        try:
            response = AgentResponse(request_id, True, run_agent(question, self.llm))
        except Exception as error:  # noqa: BLE001
            response = AgentResponse(request_id or str(uuid4()), False, error=type(error).__name__)
        self._cache[request_id] = response
        return response


def response_dict(response: AgentResponse) -> dict[str, object]:
    """转换为 API envelope，省略空字段。"""

    values = {"request_id": response.request_id, "success": response.success, "answer": response.answer, "error": response.error}
    return {key: value for key, value in values.items() if value is not None}


if __name__ == "__main__":
    def fake(text: str) -> str:
        return text.upper()

    assert run_agent(" hi ", fake) == "answer: HI"
    assert run_agent_batch(["a", "b"], fake) == ["answer: A", "answer: B"]
    try:
        run_agent(" ", fake)
    except ValueError:
        pass
    else:
        raise AssertionError("blank question should fail")
