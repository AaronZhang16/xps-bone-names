"""Read and write complete, line-aligned bone lists without Blender dependencies."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from xps_bone_names.categories import MAX_NAME_BYTES
from xps_bone_names.i18n import tr


def validate_targets(changes: Mapping[str, str]) -> set[str]:
    """Enforce the same name rules when loading a mapping and building an export copy."""
    seen = set()
    for source, target in changes.items():
        if not target.strip() or len(target.encode("utf-8")) > MAX_NAME_BYTES or any(c in target for c in ":\0\n\r\t"):
            raise ValueError(
                tr("名称为空、过长或包含不支持的符号  {}", "Empty, overlong or invalid target for {}").format(source)
            )
        if target.casefold() in seen:
            raise ValueError(tr("目标名重复  {}", "Duplicate target name  {}").format(target))
        seen.add(target.casefold())
    return seen


def _read(path: Path) -> list[str]:
    if path.suffix.lower() != ".txt":
        raise ValueError(tr("请选择 TXT 文件  {}", "Choose a TXT file instead of {}").format(path.name))
    try:
        # Universal newlines accept LF and CRLF. Only drop the final line terminator.
        with path.open(encoding="utf-8-sig") as stream:
            return [line.rstrip("\n") for line in stream]
    except UnicodeDecodeError as error:
        raise ValueError(tr("请将文件保存为 UTF-8  {}", "Save {} as UTF-8").format(path.name)) from error


def read_pair(before: Path, after: Path, bones: Sequence[str]) -> dict[str, str]:
    """Validate both complete lists before exposing any change to the preview."""
    sources, targets = _read(before), _read(after)
    if not len(sources) == len(targets) == len(bones):
        raise ValueError(
            tr(
                "骨骼数量不一致  转换前 {} 根 / 转换后 {} 根 / 模型 {} 根",
                "Bone count mismatch  Before {} / After {} / Armature {}",
            ).format(len(sources), len(targets), len(bones))
        )
    names = set(bones)
    changes: dict[str, str] = {}
    for line, (source, target) in enumerate(zip(sources, targets), 1):
        if not source.strip() or not target.strip():
            raise ValueError(
                tr(
                    "第 {} 行骨名为空，请保留原名或填写新名称",
                    "Line {} is blank. Enter the original or a new bone name",
                ).format(line)
            )
        if source in changes:
            raise ValueError(tr("第 {} 行原名重复  {}", "Line {} repeats an original name  {}").format(line, source))
        if source not in names:
            raise ValueError(
                tr("模型中找不到第 {} 行原名  {}", "No matching source bone for line {}  {}").format(line, source)
            )
        changes[source] = target
    validate_targets(changes)
    return changes


def write_pair(directory: Path, changes: Mapping[str, str]) -> tuple[Path, Path]:
    """Write in source armature order. Never overwrite an existing file or leave half a pair."""
    for source in changes:
        if not source.strip() or "\n" in source or "\r" in source:
            raise ValueError(
                tr(
                    "原骨名为空或含换行，无法写入 TXT  {!r}",
                    "Empty source name or embedded newline. Cannot write TXT  {!r}",
                ).format(source)
            )
    index = 0
    while True:
        prefix = f"bones_{index:03d}" if index else "bones"
        before, after = directory / f"{prefix}_before.txt", directory / f"{prefix}_after.txt"
        created: list[Path] = []
        try:
            for path, names in ((before, changes.keys()), (after, changes.values())):
                with path.open("x", encoding="utf-8", newline="\n") as stream:
                    created.append(path)
                    stream.writelines(name + "\n" for name in names)
            return before, after
        except (OSError, UnicodeError) as error:
            for path in created:
                path.unlink()
            if not isinstance(error, FileExistsError):
                raise
            index += 1
