"""题目 21 参考答案：模板复用与批量生成。"""

from collections.abc import Iterable

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda

_PROMPT = PromptTemplate.from_template("请用一句话回答：{question}")


def _clean_question(question: str) -> str:
    value = question.strip()
    if not value:
        raise ValueError("question cannot be blank")
    return value


def build_prompt(question: str) -> str:
    """把单个问题填入固定模板。"""

    return _PROMPT.format(question=_clean_question(question))


def build_prompts(questions: Iterable[str]) -> list[str]:
    """批量生成提示词，保持输入顺序并传播首个错误。"""

    return [build_prompt(question) for question in questions]


def build_chain(prefix: str = "请用一句话回答") -> RunnableLambda:
    """返回可 invoke 的最小 Runnable，便于接入后续模型。"""

    if not prefix.strip():
        raise ValueError("prefix cannot be blank")
    return RunnableLambda(lambda value: f"{prefix.strip()}：{_clean_question(str(value))}")


def invoke_chain(questions: Iterable[str], prefix: str = "请用一句话回答") -> list[str]:
    """批量调用 Runnable，保持输入顺序。"""

    chain = build_chain(prefix)
    return [chain.invoke(question) for question in questions]


def prompt_variables(question: str, audience: str = "用户") -> dict[str, str]:
    """返回可直接交给 PromptTemplate 的变量字典。"""

    cleaned = _clean_question(question)
    audience = audience.strip()
    if not audience:
        raise ValueError("audience cannot be blank")
    return {"question": cleaned, "audience": audience}


def build_audience_prompt(question: str, audience: str = "用户") -> str:
    """展示多个模板变量的稳定格式。"""

    values = prompt_variables(question, audience)
    return f"请面向{values['audience']}回答：{values['question']}"


if __name__ == "__main__":
    assert build_prompt("  天气？ ") == "请用一句话回答：天气？"
    assert build_prompts(["a", "b"]) == ["请用一句话回答：a", "请用一句话回答：b"]
    try:
        build_prompt(" ")
    except ValueError:
        pass
    else:
        raise AssertionError("blank question should fail")
    assert build_chain().invoke("x") == "请用一句话回答：x"
