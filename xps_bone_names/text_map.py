"""Read and write complete, line-aligned bone lists without Blender dependencies."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import Path

from xps_bone_names.categories import MAX_NAME_BYTES


def validate_targets(changes: Mapping[str, str]) -> set[str]:
    """Enforce the same name rules when loading a mapping and building an export copy."""
    seen = set()
    for source, target in changes.items():
        if not target.strip() or len(target.encode("utf-8")) > MAX_NAME_BYTES or any(c in target for c in ":\0\n\r\t"):
            raise ValueError(f"名称为空、过长或包含不支持的符号  {source}")
        if target.casefold() in seen:
            raise ValueError(f"目标名重复  {target}")
        seen.add(target.casefold())
    return seen


def _read(path: Path) -> list[str]:
    if path.suffix.lower() != ".txt":
        raise ValueError(f"请选择 TXT 文件  {path.name}")
    try:
        # Universal newlines accept LF and CRLF. Only drop the final line terminator.
        with path.open(encoding="utf-8-sig") as stream:
            return [line.rstrip("\n") for line in stream]
    except UnicodeDecodeError as error:
        raise ValueError(f"请将文件保存为 UTF-8  {path.name}") from error


def read_pair(before: Path, after: Path, bones: Sequence[str]) -> dict[str, str]:
    """Validate both complete lists before exposing any change to the preview."""
    sources, targets = _read(before), _read(after)
    if not len(sources) == len(targets) == len(bones):
        raise ValueError(f"骨骼数量不一致  转换前 {len(sources)} 根 / 转换后 {len(targets)} 根 / 模型 {len(bones)} 根")
    names = set(bones)
    changes: dict[str, str] = {}
    for line, (source, target) in enumerate(zip(sources, targets), 1):
        if not source.strip() or not target.strip():
            raise ValueError(f"第 {line} 行骨名为空，请保留原名或填写新名称")
        if source in changes:
            raise ValueError(f"第 {line} 行原名重复  {source}")
        if source not in names:
            raise ValueError(f"模型中找不到第 {line} 行原名  {source}")
        changes[source] = target
    validate_targets(changes)
    return changes


def write_pair(directory: Path, rig_name: str, changes: Mapping[str, str]) -> tuple[Path, Path]:
    """Write in source armature order. Never overwrite an existing file or leave half a pair."""
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", rig_name).strip(" .") or "XPS"
    for source in changes:
        if not source.strip() or "\n" in source or "\r" in source:
            raise ValueError(f"原骨名为空或含换行，无法写入 TXT  {source!r}")
    index = 0
    while True:
        prefix = f"{stem}_{index:03d}" if index else stem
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
