"""题目 03 参考答案：非空行与行号生成器。"""

from collections.abc import Iterator


def non_empty_lines(text: str) -> Iterator[str]:
    """去除空白行并按原顺序逐个生成内容。"""

    for line in text.splitlines():
        line = line.strip()
        if line:
            yield line


def numbered_lines(text: str) -> Iterator[tuple[int, str]]:
    """生成 (原始行号, 去空白后的内容)。"""

    for number, line in enumerate(text.splitlines(), start=1):
        value = line.strip()
        if value:
            yield number, value


if __name__ == "__main__":
    source = " a\n\n你好 \nlast"
    assert list(non_empty_lines(source)) == ["a", "你好", "last"]
    assert list(numbered_lines(source)) == [(1, "a"), (3, "你好"), (4, "last")]
    assert list(non_empty_lines("")) == []
    assert list(numbered_lines("\n  x\n")) == [(2, "x")]
    assert list(non_empty_lines("a\r\nb")) == ["a", "b"]
    assert list(numbered_lines("first\nsecond")) == [(1, "first"), (2, "second")]
