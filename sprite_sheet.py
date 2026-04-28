"""Metadata helpers for the CraftPix slime sprite pack.

The pack ships pre-rendered transparent PNG strips in the Downloads folder.
Each slime family (Slime1/Slime2/Slime3) has the same animation assets:
Idle, Walk, Run, Attack, Hurt, and Death.

The live Hermes overlay uses the transparent PNGs directly and keeps the alpha
channel intact. The front-facing row is cropped by the renderer at runtime.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

PACKAGE_ROOT = Path("/Users/juanfernandez/Downloads/craftpix-net-788364-free-slime-mobs-pixel-art-top-down-sprite-pack")
DEFAULT_SOURCE_DIR = PACKAGE_ROOT / "PNG"
DEFAULT_ASSET_DIR = Path.home() / ".hermes" / "plugins" / "slime-watchers" / "assets" / "craftpix-slime"
ROW_NAMES: List[str] = ["Slime1", "Slime2", "Slime3"]
ROW_SLUGS: List[str] = ["slime1", "slime2", "slime3"]
ASSET_NAMES: List[str] = ["Idle", "Walk", "Run", "Attack", "Hurt", "Death"]
COLUMN_NAMES: List[str] = ASSET_NAMES
FRAME_COUNT = 6
CELL_SIZE = 64
ATTRIBUTION = "CraftPix — Free Slime Mobs Pixel Art Top Down Sprite Pack"

STATE_TO_ASSET: Dict[str, str] = {
    "idle": "Idle",
    "working": "Walk",
    "thinking": "Idle",
    "celebrating": "Run",
    "sleeping": "Death",
    "error": "Hurt",
}

STATE_TO_SEQUENCE: Dict[str, List[int]] = {
    "idle": [0, 1, 2, 1],
    "working": [0, 1, 2, 3, 4, 5],
    "thinking": [0, 1, 2, 1],
    "celebrating": [0, 1, 2, 3, 4, 5],
    "sleeping": [1],
    "error": [0, 1, 2, 3],
}


@dataclass(frozen=True)
class FrameRef:
    row_index: int
    row_name: str
    row_slug: str
    asset_name: str
    filename: str
    path: str


def asset_filename(row_name: str, asset_name: str) -> str:
    return f"{row_name}_{asset_name}_without_shadow.png"


def resolve_asset_path(row_slug: str, asset_name: str, *, asset_dir: Path = DEFAULT_ASSET_DIR, source_dir: Path = DEFAULT_SOURCE_DIR) -> Path:
    row_name = ROW_NAMES[ROW_SLUGS.index(row_slug)]
    return source_dir / row_name / "Without_shadow" / asset_filename(row_name, asset_name)


def iter_frame_refs() -> List[FrameRef]:
    refs: List[FrameRef] = []
    for row_index, (row_name, row_slug) in enumerate(zip(ROW_NAMES, ROW_SLUGS)):
        for asset_name in ASSET_NAMES:
            path = resolve_asset_path(row_slug, asset_name)
            refs.append(
                FrameRef(
                    row_index=row_index,
                    row_name=row_name,
                    row_slug=row_slug,
                    asset_name=asset_name,
                    filename=path.name,
                    path=str(path),
                )
            )
    return refs


def build_manifest() -> dict:
    rows = []
    for row_index, (row_name, row_slug) in enumerate(zip(ROW_NAMES, ROW_SLUGS)):
        rows.append(
            {
                "index": row_index,
                "name": row_name,
                "slug": row_slug,
                "assets": [
                    {
                        "index": asset_index,
                        "name": asset_name,
                        "filename": asset_filename(row_name, asset_name),
                        "path": str(resolve_asset_path(row_slug, asset_name)),
                    }
                    for asset_index, asset_name in enumerate(ASSET_NAMES)
                ],
            }
        )

    return {
        "pack_name": "craftpix_slime_pack",
        "attribution": ATTRIBUTION,
        "source_dir": str(DEFAULT_SOURCE_DIR),
        "asset_dir": str(DEFAULT_ASSET_DIR),
        "rows": rows,
        "assets": list(ASSET_NAMES),
        "state_map": STATE_TO_ASSET,
        "sequence_map": STATE_TO_SEQUENCE,
        "frame_count": FRAME_COUNT,
        "cell_size": CELL_SIZE,
        "notes": [
            "Use the PNG/Slime*/Without_shadow/*.png files for the live overlay.",
            "The overlay keeps PNG alpha intact so the background stays transparent.",
            f"Credit the asset source as: {ATTRIBUTION}.",
        ],
    }


def build_slice_plan(image_width: int, image_height: int) -> dict:
    return {
        "image_width": image_width,
        "image_height": image_height,
        "rows": len(ROW_NAMES),
        "columns": len(ASSET_NAMES),
        "mode": "pre-rendered-pack",
        "cell_size": CELL_SIZE,
    }


def build_state_frame_sequence(state: str) -> List[int]:
    return STATE_TO_SEQUENCE.get(state, STATE_TO_SEQUENCE["idle"])


def build_export_commands() -> dict:
    return {
        "source_dir": str(DEFAULT_SOURCE_DIR),
        "asset_dir": str(DEFAULT_ASSET_DIR),
        "suggested_steps": [
            "Use the Without_shadow PNGs directly in the live renderer.",
            "Keep the PNG alpha channel intact so the overlay background stays transparent.",
            f"Credit the asset source as: {ATTRIBUTION}.",
        ],
    }
