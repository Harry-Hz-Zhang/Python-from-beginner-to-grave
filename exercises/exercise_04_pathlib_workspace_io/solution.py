from __future__ import annotations

import os
import tempfile
from pathlib import Path


def read_text(path: str | Path) -> str:
    """读取指定路径的文本内容，强制采用 UTF-8 编码。
    
    【核心设计】：
    1. 接受 str | Path 联合类型：提高接口亲和力，调用方无论是传入字符串路径还是 Path 对象均能无缝适配。
    2. 编码显式指定 encoding="utf-8"：跨平台（尤其是在 Windows 默认编码为 GBK 的环境下）杜绝乱码隐患。
    3. 异常自然传播：不盲目捕获 FileNotFoundError，让底层异常原样抛出，保留最真实的失败原因。
    """
    return Path(path).read_text(encoding="utf-8")


def write_text(path: str | Path, content: str) -> None:
    """覆盖写入文本内容到指定路径（要求父目录已存在）。
    
    采用标准库 Path.write_text，完成数据的即时写入并覆盖旧有内容。
    """
    Path(path).write_text(content, encoding="utf-8")


def append_text(path: str | Path, content: str) -> None:
    """以追加模式 (mode='a') 写入文本，常用于日志流与审计流水。
    
    使用 with Path(path).open(...) 上下文管理器，离开代码块时自动执行 flush 与 close，
    防止因程序异常发生文件描述符泄漏（File Descriptor Leak）。
    """
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(content)


def ensure_within(root: str | Path, candidate: str | Path) -> Path:
    """路径沙箱安全校验：解析 candidate 并严格防御工作区目录穿越（Path Traversal）。
    
    【安全防御核心机制】：
    1. Agent 系统经常接收 LLM 或外部不可信用户输入的路径（例如 '../../etc/passwd' 或绝对路径 '/root'）。
    2. 先通过 Path.resolve() 将根目录和候选路径全部标准化，解析掉所有相对层级 `.`、`..` 以及符号链接。
    3. 利用 target.relative_to(base) 进行严格的前缀层级判断。如果 candidate 解析后位于 base 目录树之外，
       relative_to 会直接抛出 ValueError。我们捕获后将其包装为更具业务语义的 "path escapes workspace" 异常。
    """
    base = Path(root).resolve()
    target_path = Path(candidate)
    # 处理相对路径与绝对路径两种输入场景
    target = (base / target_path).resolve() if not target_path.is_absolute() else target_path.resolve()

    try:
        target.relative_to(base)
    except ValueError as error:
        raise ValueError("path escapes workspace") from error
    return target


def atomic_write_text(path: str | Path, content: str) -> None:
    """原子写入文本文件：利用同目录临时文件与 os.replace 避免并发脏读或崩溃导致文件损坏。
    
    【工业级文件原子落盘三部曲】：
    1. 同一文件系统下创建临时文件：
       使用 tempfile.mkstemp(..., dir=target.parent) 在同一父目录下生成随机隐藏临时文件。
       原因：os.replace（底层 rename 系统调用）要求源文件与目标文件处于同一文件系统/挂载分区，
       才能由操作系统内核保障原子性（Atomic），不发生跨设备拷贝。
    2. 物理落盘刷盘（fsync）：
       写入数据后执行 stream.flush() 刷新应用层缓冲，接着执行 os.fsync(fd) 强制操作系统将内核页缓存
       直接写入物理存储介质，防止服务器突然断电导致写入空内容。
    3. 原子替换（os.replace）：
       内核级原子替换旧文件。如果前两步任意环节发生异常（如磁盘满、权限异常），直接进入 except 块
       删除未完成的临时文件（os.unlink），旧文件保持完好无损，杜绝“半写入损坏（Partial Write Corruption）”。
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        # 清理异常遗留的临时文件
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def read_lines(path: str | Path, *, skip_empty: bool = False) -> list[str]:
    """读取文本行列表，支持去除换行符，并可选过滤空白行。
    
    返回类型严格为 list[str]。
    当 skip_empty=True 时，过滤掉仅包含空白字符（空格、换行、制表符）的行，但保留有效行原本的内联空格。
    """
    lines = read_text(path).splitlines()
    return [line for line in lines if line.strip()] if skip_empty else lines


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    # 模块自测断言（覆盖工作区沙箱、原子写、追加与异常防御）
    with TemporaryDirectory() as tmp_dir:
        root_dir = Path(tmp_dir)
        config_file = ensure_within(root_dir, "configs/settings.json")

        # 1. 原子写入与读取测试
        atomic_write_text(config_file, "{\n  \"model\": \"gpt-5.4\"\n}\n\n")
        assert config_file.exists()
        assert read_lines(config_file, skip_empty=True) == ["{", '  "model": "gpt-5.4"', "}"]

        # 2. 追加测试
        append_text(config_file, "// comment\n")
        assert read_text(config_file).endswith("// comment\n")

        # 3. 目录穿越攻击防御测试
        try:
            ensure_within(root_dir, "../../etc/passwd")
            raise AssertionError("Should reject directory traversal")
        except ValueError as err:
            assert "path escapes workspace" in str(err)

        # 4. 绝对路径逃逸防御测试
        try:
            ensure_within(root_dir, "/var/log/syslog")
            raise AssertionError("Should reject absolute path escape")
        except ValueError as err:
            assert "path escapes workspace" in str(err)

        # 5. 文件不存在异常传播
        try:
            read_text(root_dir / "not_exist.txt")
            raise AssertionError("Should raise FileNotFoundError")
        except FileNotFoundError:
            pass

    print("Exercise 04 verified successfully!")

