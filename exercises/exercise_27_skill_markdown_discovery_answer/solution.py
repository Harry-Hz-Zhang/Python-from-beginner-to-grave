"""题目 27 参考答案：读取标题并扫描目录。"""

from dataclasses import dataclass
from pathlib import Path


def read_title(path: str | Path) -> str:
    """返回 Markdown 第一个一级标题。"""

    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line.removeprefix("# ").strip()
    raise ValueError("markdown title not found")


def list_titles(directory: str | Path) -> list[str]:
    """按文件名排序读取目录中的 Markdown 标题，跳过无标题文件。"""

    titles: list[str] = []
    for path in sorted(Path(directory).glob("*.md")):
        try:
            titles.append(read_title(path))
        except ValueError:
            continue
    return titles


@dataclass(frozen=True, slots=True)
class SkillMeta:
    name: str
    description: str
    allowed_tools: tuple[str, ...] = ()


def read_skill(path: str | Path) -> SkillMeta:
    """解析简单 frontmatter（不引入 YAML 依赖）。"""

    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("frontmatter required")
    fields: dict[str, str] = {}
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), -1)
    if end < 0:
        raise ValueError("frontmatter not closed")
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if not sep or key.strip() in fields:
            raise ValueError("invalid frontmatter")
        fields[key.strip()] = value.strip()
    if not fields.get("name"):
        raise ValueError("name required")
    tools = tuple(item.strip() for item in fields.get("allowed-tools", "").split(",") if item.strip())
    return SkillMeta(fields["name"], fields.get("description", ""), tools)


def list_skills(directory: str | Path) -> list[SkillMeta]:
    """扫描目录中的 Skill.md 并按 name 排序，跳过非法文件。"""

    result: list[SkillMeta] = []
    for path in sorted(Path(directory).glob("*.md")):
        try:
            result.append(read_skill(path))
        except ValueError:
            continue
    return sorted(result, key=lambda item: item.name)


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "a.md").write_text("# A\n", encoding="utf-8")
        (root / "b.md").write_text("没有标题\n", encoding="utf-8")
        assert list_titles(root) == ["A"]
