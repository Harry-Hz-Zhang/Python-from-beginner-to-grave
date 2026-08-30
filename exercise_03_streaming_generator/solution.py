
from typing import Iterator

def non_empty_lines(text: str) -> Iterator[str]:
    for line in text.splitlines():
        if line:
            yield line

def numbered_lines(text: str) -> Iterator[tuple[int, str]]:
    for idx, line in enumerate(text.splitlines()):
        v = line.strip()
        if v:
            yield idx, v

if __name__ == "__main__":
    test = "a\n\nb"
    assert list(non_empty_lines(test)) == ["a", "b"]
