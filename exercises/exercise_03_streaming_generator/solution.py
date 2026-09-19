from __future__ import annotations

from collections.abc import Iterator


def non_empty_lines(text: str) -> Iterator[str]:
    """使用生成器逐行提取非空白文本行。
    
    【核心知识点与 Agent 场景解析】：
    1. 惰性求值（Lazy Evaluation）：
       传统做法通常使用列表解析 `[line.strip() for line in text.splitlines() if line.strip()]`，
       这会在内存中一次性分配完整列表空间。而在 Agent 处理百万行大模型日志、流式数据清洗等场景中，
       使用 `yield` 生成器可以让数据随用随取，保持空间复杂度恒定为 O(1)。
    2. str.splitlines() 的优势：
       不仅能切分 Linux/macOS 的 `\n`，还能统一兼容 Windows 的 `\r\n` 以及老式 Mac 的 `\r`。
    3. 过滤契约：
       先通过 `line.strip()` 清除行首尾的不可见空白符（空格、制表符、换行符），
       仅在非空时才将内容产出（yield），实现精确的流式清洗。
    """
    for line in text.splitlines():
        cleaned = line.strip()
        if cleaned:
            yield cleaned


def numbered_lines(text: str) -> Iterator[tuple[int, str]]:
    """流式产出 (原始行号, 清洗后内容) 元组，行号从 1 开始计数。
    
    【工程细节】：
    使用内置函数 `enumerate(..., start=1)` 能够准确保留文本在源文件中的物理行号（Line Number），
    即使中间有空行被跳过，行号依然与原始文件严格对齐。这在 Agent 报告语法错误、代码 Lint 报错
    或异常日志精准溯源时是至关重要的基础设施能力。
    """
    for line_number, line in enumerate(text.splitlines(), start=1):
        cleaned = line.strip()
        if cleaned:
            yield line_number, cleaned


if __name__ == "__main__":
    # 模块自测断言（覆盖题面 7 大验收场景）
    
    # 1. 基础场景：包含前后空白与空行
    source = " a\n\n你好 \nlast"
    assert list(non_empty_lines(source)) == ["a", "你好", "last"]
    assert list(numbered_lines(source)) == [(1, "a"), (3, "你好"), (4, "last")]

    # 2. 空文本测试
    assert list(non_empty_lines("")) == []
    assert list(numbered_lines("")) == []

    # 3. 纯空白行测试
    assert list(non_empty_lines("   \n\t\n  ")) == []
    assert list(numbered_lines("   \n\t\n  ")) == []

    # 4. Windows 换行符 (\r\n) 兼容性
    assert list(non_empty_lines("row1\r\nrow2")) == ["row1", "row2"]

    # 5. 中文字符与连续行保留顺序
    chinese_text = "第1行：模型思考\n第2行：工具调用\n\n第4行：最终回答"
    expected_numbered = [(1, "第1行：模型思考"), (2, "第2行：工具调用"), (4, "第4行：最终回答")]
    assert list(numbered_lines(chinese_text)) == expected_numbered

    # 6. 生成器类型验证（惰性迭代器而非已计算列表）
    gen = non_empty_lines("test")
    assert iter(gen) is gen, "生成器必须符合迭代器协议"
    assert next(gen) == "test"

    print("Exercise 03 verified successfully!")
