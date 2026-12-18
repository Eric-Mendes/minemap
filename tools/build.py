#!/usr/bin/env python3
"""Package the datapack into a zip that players can drop into a world.

Usage:
    python3 tools/build.py                   # writes dist/minemap.zip
    python3 tools/build.py -o my-pack.zip

Only the files Minecraft reads are included: pack.mcmeta, data/, every
overlay folder listed in pack.mcmeta, plus LICENSE and README.md.
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packlib  # noqa: E402

TOP_LEVEL_FILES = ["pack.mcmeta", "LICENSE", "README.md"]
# Fixed timestamp so the same sources always give the same zip.
FIXED_DATE = (2020, 1, 1, 0, 0, 0)


def pack_files(root: Path = packlib.ROOT) -> list[Path]:
    folders = ["data"] + [o.directory for o in packlib.overlays(root)]
    files = [root / name for name in TOP_LEVEL_FILES if (root / name).is_file()]
    for folder in folders:
        files += sorted(p for p in (root / folder).rglob("*") if p.is_file())
    return files


def build(output: Path, root: Path = packlib.ROOT) -> list[str]:
    output.parent.mkdir(parents=True, exist_ok=True)
    names = []
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in pack_files(root):
            name = path.relative_to(root).as_posix()
            info = zipfile.ZipInfo(name, FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())
            names.append(name)
    return names


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-o", "--output", type=Path, default=packlib.ROOT / "dist" / "minemap.zip")
    args = parser.parse_args()
    names = build(args.output)
    print(f"Wrote {args.output} ({len(names)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
