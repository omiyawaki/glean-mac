#!/usr/bin/env python3
"""Render the drawing layers and overlay them on locked-23 at 1024 and 32 px."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
REF_DIR = ROOT / "reference"
LOCKED = REF_DIR / "locked-23.jpg"
LOCKED_META = REF_DIR / "locked.json"
WORKSPACE = ROOT / "drawing" / "workspace.svg"
OUT = REPO / ".build" / "icon-design" / "ginkgo"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def main() -> None:
    inkscape = shutil.which("inkscape")
    magick = shutil.which("magick")
    if not inkscape or not magick:
        sys.exit("need inkscape and magick on PATH")
    meta = json.loads(LOCKED_META.read_text())
    digest = sha256(LOCKED)
    if digest != meta["sha256"]:
        sys.exit(f"locked-23 hash mismatch: {digest}")
    OUT.mkdir(parents=True, exist_ok=True)
    drawing_1024 = OUT / "drawing-1024.png"
    drawing_32 = OUT / "drawing-32.png"
    ref_32 = OUT / "locked-23-32.png"
    preview = OUT / "loop-preview.png"
    diff_1024 = OUT / "loop-diff.png"

    run(
        [
            inkscape,
            str(WORKSPACE),
            f"--actions=select-by-id:layer-reference;selection-hide;"
            f"export-filename:{drawing_1024};export-type:png;"
            "export-width:1024;export-height:1024;export-area-page;"
            "export-background-opacity:0;export-do",
        ]
    )
    if not drawing_1024.is_file():
        sys.exit(f"inkscape did not write {drawing_1024}")
    run(["magick", str(drawing_1024), "-resize", "32x32", str(drawing_32)])
    run(["magick", str(LOCKED), "-resize", "32x32", str(ref_32)])
    run(
        [
            "magick",
            str(LOCKED),
            str(drawing_1024),
            "-compose",
            "difference",
            "-composite",
            str(diff_1024),
        ]
    )
    run(
        [
            "magick",
            "(",
            str(LOCKED),
            ")",
            "(",
            str(drawing_1024),
            ")",
            "(",
            str(diff_1024),
            ")",
            "+append",
            "(",
            str(ref_32),
            "-filter",
            "point",
            "-resize",
            "1024x1024",
            ")",
            "(",
            str(drawing_32),
            "-filter",
            "point",
            "-resize",
            "1024x1024",
            ")",
            "+append",
            "-append",
            str(preview),
        ]
    )
    print(f"wrote {preview}")
    print("row 1: locked-23 | drawing 1024 | difference")
    print("row 2: locked-23 at 32 (nearest) | drawing at 32 (nearest)")


if __name__ == "__main__":
    main()
