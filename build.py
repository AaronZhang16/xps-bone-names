"""Build both Blender packages from one source tree. Only the interface language differs."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from xps_bone_names import bl_info

ROOT = Path(__file__).resolve().parent
ADDON = ROOT / "xps_bone_names"
LANGUAGES = ("zh_CN", "en")


def build(language: str = "zh_CN", output_dir: Path = ROOT / "dist") -> Path:
    """Build an installable ZIP with the same module path for both editions."""
    if language not in LANGUAGES:
        raise ValueError(f"Unsupported language {language!r}")
    version = ".".join(map(str, bl_info["version"]))
    output = output_dir / f"{ADDON.name}-{version}-{language}.zip"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(ADDON.glob("*.py")):
            content = path.read_bytes()
            if path.name == "__init__.py":
                marker = b'LANGUAGE = "zh_CN"'
                if content.count(marker) != 1:
                    raise ValueError("Missing or ambiguous language setting")
                content = content.replace(marker, f'LANGUAGE = "{language}"'.encode("ascii"))
            archive.writestr(path.relative_to(ROOT).as_posix(), content)
    return output


if __name__ == "__main__":
    for locale in LANGUAGES:
        print(build(locale))
