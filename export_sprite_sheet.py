#!/usr/bin/env python3
"""Export every sprite-sheet cell as an individual PNG.

This script uses the exact grid line coordinates from sprite_sheet.py, so it
crops only the sprite cells and skips the title / labels.

Output structure:
    assets/slime-sheet/<row_slug>/<row_slug>_<column_slug>.png

Example:
    assets/slime-sheet/slime_rojo/slime_rojo_idle.png
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sprite_sheet import DEFAULT_EXPORT_DIR, DEFAULT_SOURCE_IMAGE, build_manifest, get_cell_box

try:
    from PIL import Image
except Exception as exc:  # pragma: no cover
    raise SystemExit(f"Pillow is required to export sprites: {exc}")


def export_sheet(source_image: Path, output_dir: Path) -> int:
    image = Image.open(source_image).convert("RGBA")
    manifest = build_manifest()
    output_dir.mkdir(parents=True, exist_ok=True)
    count = 0

    for row in manifest["rows"]:
        row_dir = output_dir / row["slug"]
        row_dir.mkdir(parents=True, exist_ok=True)
        row_index = row["index"]
        for frame in row["frames"]:
            col_index = frame["index"]
            box = get_cell_box(row_index, col_index)
            crop = image.crop(box)
            out_path = row_dir / frame["filename"]
            crop.save(out_path)
            count += 1

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Export slime sprite sheet frames")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE_IMAGE)
    parser.add_argument("--output", type=Path, default=DEFAULT_EXPORT_DIR)
    args = parser.parse_args()

    count = export_sheet(args.source, args.output)
    print(f"Exported {count} frames to {args.output}")


if __name__ == "__main__":
    main()
