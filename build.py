"""Package just the Blender add-on, without tests, caches or repository files."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
ADDON = ROOT / "xps_bone_names"


def build() -> Path:
    """Return the path to the installable ZIP."""
    output = ROOT / "dist" / f"{ADDON.name}.zip"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(ADDON.glob("*.py")):
            archive.write(path, path.relative_to(ROOT))
    return output


if __name__ == "__main__":
    print(build())
