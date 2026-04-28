#!/usr/bin/env python3
"""Build a contact sheet preview of the CraftPix slime sprite animations."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from sprite_sheet import ATTRIBUTION, ROW_SLUGS, STATE_TO_ASSET, STATE_TO_SEQUENCE, resolve_asset_path

PLUGIN_DIR = Path(__file__).resolve().parent
DEFAULT_ROW = ROW_SLUGS[0]
STATE_ORDER = ["idle", "working", "thinking", "celebrating", "sleeping", "error"]


def load_frame(row_slug: str, asset_name: str, frame_index: int) -> Image.Image:
    source = resolve_asset_path(row_slug, asset_name)
    strip = Image.open(source).convert("RGBA")
    frame = strip.crop((frame_index * 64, 0, (frame_index + 1) * 64, 64))
    return frame


def best_font(size: int = 16):
    for name in ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"]:
        try:
            return ImageFont.truetype(name, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def build_preview(row_slug: str, output: Path) -> Path:
    cell_w, cell_h = 200, 160
    cols = 4
    rows = len(STATE_ORDER)
    canvas = Image.new("RGBA", (cols * cell_w + 200, rows * cell_h + 60), (245, 247, 250, 255))
    draw = ImageDraw.Draw(canvas)
    font = best_font(16)
    small = best_font(12)

    draw.text((20, 12), f"CraftPix slime preview — {row_slug}", fill=(30, 30, 30, 255), font=font)
    draw.text((20, 34), ATTRIBUTION, fill=(90, 90, 90, 255), font=small)

    for row_i, state in enumerate(STATE_ORDER):
        y0 = 60 + row_i * cell_h
        draw.text((20, y0 + 20), state.upper(), fill=(50, 50, 50, 255), font=font)
        asset_name = STATE_TO_ASSET[state]
        seq = STATE_TO_SEQUENCE[state]
        for col_i in range(cols):
            x0 = 160 + col_i * cell_w
            box = (x0, y0, x0 + cell_w - 10, y0 + cell_h - 10)
            draw.rounded_rectangle(box, radius=12, fill=(255, 255, 255, 255), outline=(210, 214, 220, 255), width=2)
            frame = load_frame(row_slug, asset_name, seq[col_i % len(seq)])
            frame.thumbnail((cell_w - 50, cell_h - 55), Image.Resampling.NEAREST)
            fx = x0 + (cell_w - 10 - frame.width) // 2
            fy = y0 + 12
            canvas.alpha_composite(frame, (fx, fy))
            draw.text((x0 + 12, y0 + cell_h - 28), asset_name, fill=(70, 70, 70, 255), font=small)
            draw.text((x0 + 12, y0 + cell_h - 14), f"frame {seq[col_i % len(seq)]}", fill=(120, 120, 120, 255), font=small)

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--row", default=DEFAULT_ROW)
    parser.add_argument("--output", default=str(PLUGIN_DIR / "assets" / "preview-craftpix-slime.png"))
    args = parser.parse_args()
    output = build_preview(args.row, Path(args.output))
    print(output)


if __name__ == "__main__":
    main()
