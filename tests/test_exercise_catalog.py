"""题库自身的最小回归测试：防止漏题、断号或题面缺少验收契约。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).parents[1]
EXERCISES_DIR = ROOT / "exercises"


def _exercise_directories() -> list[Path]:
    """只返回题面目录，排除 ``*_answer`` 参考工程目录。"""

    return sorted(path for path in EXERCISES_DIR.glob("exercise_*") if path.is_dir() and not path.name.endswith("_answer"))


def test_catalog_contains_fifty_one_ordered_exercises() -> None:
    """每个练习目录必须可编译，且编号从 01 连续到 51。"""

    directories = _exercise_directories()
    assert len(directories) == 51
    assert [directory.name.split("_", 2)[1] for directory in directories] == [f"{i:02d}" for i in range(1, 52)]
    for directory in directories:
        source = (directory / "__init__.py").read_text(encoding="utf-8")
        compile(source, str(directory / "__init__.py"), "exec")


def test_each_exercise_has_actionable_prompt() -> None:
    """题面必须同时包含目标、实现要求和验收标准。"""
    for path in sorted(directory / "__init__.py" for directory in _exercise_directories()):
        content = path.read_text(encoding="utf-8")
        assert "必须定义" in content, path
        assert "必须掌握" in content, path
        assert "验收" in content, path
        assert len(content) >= 400, path


def test_answer_catalog_contains_fifty_one_standalone_projects() -> None:
    """每道题都必须有一个可编译的独立参考答案入口。"""

    answers = sorted(path for path in EXERCISES_DIR.glob("exercise_*_answer") if path.is_dir())
    assert len(answers) == 51
    assert [path.name.split("_", 2)[1] for path in answers] == [f"{i:02d}" for i in range(1, 52)]
    for answer in answers:
        solution = answer / "solution.py"
        assert solution.is_file(), answer
        compile(solution.read_text(encoding="utf-8"), str(solution), "exec")


def test_beginner_answers_stay_short() -> None:
    """入门主线答案保持在可读范围内；第 01 题沿用原参考答案。"""
    for number in range(2, 21):
        answer = next(EXERCISES_DIR.glob(f"exercise_{number:02d}_*_answer/solution.py"))
        lines = len(answer.read_text(encoding="utf-8").splitlines())
        assert 30 <= lines <= 90, answer


def test_intermediate_answers_have_room_for_frameworks() -> None:
    """21-35 允许框架题变长，但仍设置一个可审查的上限。"""
    for number in range(21, 36):
        answer = next(EXERCISES_DIR.glob(f"exercise_{number:02d}_*_answer/solution.py"))
        assert len(answer.read_text(encoding="utf-8").splitlines()) <= 130, answer


def test_reference_answers_use_pep695_for_generic_declarations() -> None:
    """参考答案不得重新引入 Python 3.11 及更早版本的 TypeVar/Generic 声明。"""
    for path in EXERCISES_DIR.glob("exercise_*_answer/**/*.py"):
        source = path.read_text(encoding="utf-8")
        assert "TypeVar(" not in source, path
        assert "ParamSpec(" not in source, path
        assert "Generic[" not in source, path


def test_advanced_answers_have_a_reasonable_ceiling() -> None:
    """选修/综合答案允许超过 100 行，但不应无限膨胀。"""
    for number in range(36, 51):
        answer = next(EXERCISES_DIR.glob(f"exercise_{number:02d}_*_answer/solution.py"))
        assert len(answer.read_text(encoding="utf-8").splitlines()) <= 140, answer


def test_final_answer_has_exam_sized_but_bounded_business_code() -> None:
    """第 51 题允许拆包，但业务答案仍需处于 400-900 行的可审查范围。"""
    answer_dir = EXERCISES_DIR / "exercise_51_agent_application_final_answer"
    python_files = [path for path in answer_dir.glob("*.py") if path.name != "test_solution.py"]
    lines = sum(len(path.read_text(encoding="utf-8").splitlines()) for path in python_files)
    assert 400 <= lines <= 900
