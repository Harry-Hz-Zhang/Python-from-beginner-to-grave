"""题目 28 参考答案：读取并检查 zip 成员。"""

from pathlib import Path
from zipfile import ZipFile


def zip_names(path: str | Path) -> list[str]:
    """按压缩包原顺序返回文件名。"""

    with ZipFile(path) as archive:
        return archive.namelist()


def contains(path: str | Path, name: str) -> bool:
    """判断压缩包是否包含指定名称。"""

    return name in zip_names(path)


def required_names(path: str | Path, names: set[str]) -> bool:
    """判断压缩包是否包含一组必需文件。"""

    return names.issubset(zip_names(path))


def validate_archive(path: str | Path, required: set[str], max_files: int = 100) -> None:
    """检查必需成员、数量上限和路径穿越。"""

    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) > max_files or not required.issubset(names) or len(names) != len(set(names)):
            raise ValueError("invalid archive members")
        if any(Path(name).is_absolute() or ".." in Path(name).parts for name in names):
            raise ValueError("archive path escapes target")


def extract_safe(path: str | Path, target: str | Path) -> list[Path]:
    """安全解压并返回写入文件列表。"""

    root = Path(target).resolve()
    with ZipFile(path) as archive:
        outputs: list[Path] = []
        for info in archive.infolist():
            destination = (root / info.filename).resolve()
            destination.relative_to(root)
            if info.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(info))
            outputs.append(destination)
        return outputs


def archive_manifest(path: str | Path) -> tuple[tuple[str, int], ...]:
    """返回稳定的成员名与未压缩大小清单。"""

    with ZipFile(path) as archive:
        return tuple((info.filename, info.file_size) for info in archive.infolist())


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        path = Path(directory) / "skill.zip"
        with ZipFile(path, "w") as archive:
            archive.writestr("SKILL.md", "# demo")
        assert zip_names(path) == ["SKILL.md"]
        assert contains(path, "SKILL.md") and not contains(path, "missing")
        assert required_names(path, {"SKILL.md"})
        assert not required_names(path, {"SKILL.md", "README.md"})
