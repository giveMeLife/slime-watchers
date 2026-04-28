"""Runtime renderer for the CraftPix slime sprites.

The live Hermes overlay uses the transparent PNG strips from the CraftPix pack
and keeps the alpha channel intact. The renderer shows a front-facing row from
those strips and maps Hermes states to the most fitting animation strip.
"""

from __future__ import annotations

import random
import tkinter as tk
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sprite_sheet import (
    ASSET_NAMES,
    CELL_SIZE,
    DEFAULT_ASSET_DIR,
    DEFAULT_SOURCE_DIR,
    FRAME_COUNT,
    ROW_SLUGS,
    STATE_TO_ASSET,
    STATE_TO_SEQUENCE,
    resolve_asset_path,
)

# Re-export for backward compatibility (tests import these from sheet_creature)
STATE_TO_SEQUENCE = STATE_TO_SEQUENCE
STATE_TO_ASSET = STATE_TO_ASSET


class SpriteSheetUnavailable(RuntimeError):
    pass


class CraftPixAtlas:
    """Load a CraftPix strip and return cropped frame images."""

    def __init__(
        self,
        master: tk.Misc | None = None,
        asset_dir: Path = DEFAULT_ASSET_DIR,
        source_dir: Path = DEFAULT_SOURCE_DIR,
    ):
        self.master = master
        self.asset_dir = asset_dir
        self.source_dir = source_dir
        self._strip_cache: Dict[Tuple[int, int], tk.PhotoImage] = {}
        self._frame_cache: Dict[Tuple[int, int, int], tk.PhotoImage] = {}

    def _strip_path(self, row_index: int, asset_index: int) -> Path:
        row_slug = ROW_SLUGS[row_index]
        asset_name = ASSET_NAMES[asset_index]
        return resolve_asset_path(
            row_slug, asset_name, asset_dir=self.asset_dir, source_dir=self.source_dir
        )

    def strip(self, row_index: int, asset_index: int) -> tk.PhotoImage:
        key = (row_index, asset_index)
        if key in self._strip_cache:
            return self._strip_cache[key]

        path = self._strip_path(row_index, asset_index)
        if not path.exists():
            raise SpriteSheetUnavailable(f"CraftPix sprite not found: {path}")

        image = tk.PhotoImage(file=str(path), master=self.master)
        self._strip_cache[key] = image
        return image

    def frame(self, row_index: int, asset_index: int, frame_index: int) -> tk.PhotoImage:
        key = (row_index, asset_index, frame_index)
        if key in self._frame_cache:
            return self._frame_cache[key]

        if not (0 <= frame_index < FRAME_COUNT):
            raise SpriteSheetUnavailable(f"Frame index out of range: {frame_index}")

        source = self.strip(row_index, asset_index)
        frame = tk.PhotoImage(master=self.master, width=CELL_SIZE, height=CELL_SIZE)
        x0 = frame_index * CELL_SIZE
        frame.tk.call(
            str(frame), "copy", str(source), "-from", x0, 0, x0 + CELL_SIZE, CELL_SIZE
        )
        self._frame_cache[key] = frame
        return frame


class SheetCreature:
    """Animated front-facing CraftPix slime for the Hermes desktop overlay."""

    def __init__(
        self,
        canvas,
        cx: int = 70,
        cy: int = 96,
        body_color: Optional[str] = None,
        row_slug: Optional[str] = None,
        row_index: Optional[int] = None,
        asset_dir: Path = DEFAULT_ASSET_DIR,
        source_dir: Path = DEFAULT_SOURCE_DIR,
    ):
        self.canvas = canvas
        self.cx = cx
        self.cy = cy
        self.state = "idle"
        self.state_text = ""
        self.anim_t = 0.0
        self._sprite_label: Optional[tk.Label] = None
        self._bubble_label: Optional[tk.Label] = None
        self._sprite_image: Optional[tk.PhotoImage] = None
        self._frame_index = 0
        self._frame_clock = 0.0
        self._body_color = body_color
        self.atlas = CraftPixAtlas(canvas, asset_dir=asset_dir, source_dir=source_dir)
        self.row_index = self._choose_row_index(row_slug=row_slug, row_index=row_index)
        self.row_slug = ROW_SLUGS[self.row_index]
        self._state_assets = dict(STATE_TO_ASSET)
        self._state_sequences = dict(STATE_TO_SEQUENCE)
        self._display_scale = 1
        self._frame_delays = {
            "idle": 0.75,
            "working": 0.12,
            "thinking": 0.18,
            "celebrating": 0.14,
            "sleeping": 1.1,
            "error": 0.10,
        }
        self._display_scale = 2
        self._scaled_cache: Dict[Tuple[int, int, int, int], tk.PhotoImage] = {}

    def _load_scaled_frame(self, row_index: int, asset_index: int, frame_index: int) -> tk.PhotoImage:
        scale = self._display_scale
        key = (row_index, asset_index, frame_index, scale)
        if key in self._scaled_cache:
            return self._scaled_cache[key]

        # Intentar PIL primero (preserva transparencia al escalar)
        if scale > 1:
            try:
                from PIL import Image
                import io
                path = self.atlas._strip_path(row_index, asset_index)
                img = Image.open(str(path))
                x0 = frame_index * CELL_SIZE
                crop = img.crop((x0, 0, x0 + CELL_SIZE, CELL_SIZE))
                scaled = crop.resize((CELL_SIZE * scale, CELL_SIZE * scale), Image.NEAREST)
                buf = io.BytesIO()
                scaled.save(buf, format="png")
                photo = tk.PhotoImage(data=buf.getvalue(), master=self.canvas)
                self._scaled_cache[key] = photo
                return photo
            except Exception:
                pass  # fallback a zoom sin escalar (scale=1)

        frame = self.atlas.frame(row_index, asset_index, frame_index)
        self._scaled_cache[key] = frame
        return frame

    def _choose_row_index(self, row_slug: Optional[str], row_index: Optional[int]) -> int:
        if row_index is not None and 0 <= row_index < len(ROW_SLUGS):
            return row_index
        if row_slug and row_slug in ROW_SLUGS:
            return ROW_SLUGS.index(row_slug)
        return random.randrange(len(ROW_SLUGS))

    def set_state(self, state: str, text: str = ""):
        self.state = state
        if not text:
            text = {
                "working": "Working\u2026",
                "thinking": "\u2026",
                "celebrating": "Done!",
                "sleeping": "Zzz",
                "error": "Oops!",
            }.get(state, "")
        self.state_text = text
        self._frame_clock = 0.0
        self._frame_index = 0
        if self._bubble_label is not None:
            self._update_bubble()

    def _current_sequence(self) -> List[int]:
        return self._state_sequences.get(self.state, self._state_sequences["idle"])

    def _current_asset_index(self) -> int:
        asset_name = self._state_assets.get(self.state, "Idle")
        return ASSET_NAMES.index(asset_name)

    def _ensure_sprite_label(self) -> Optional[tk.Label]:
        if self._sprite_label is None:
            root = getattr(self.canvas, "winfo_toplevel", lambda: None)()
            if root is None:
                return None
            self._sprite_label = tk.Label(
                root,
                bd=0,
                highlightthickness=0,
                borderwidth=0,
                relief="flat",
                bg="systemTransparent",
                compound="center",
            )
        return self._sprite_label

    def _ensure_bubble_label(self) -> Optional[tk.Label]:
        if self._bubble_label is None:
            root = getattr(self.canvas, "winfo_toplevel", lambda: None)()
            if root is None:
                return None
            self._bubble_label = tk.Label(
                root,
                bd=0,
                highlightthickness=0,
                borderwidth=1,
                relief="solid",
                bg="#ffffff",
                fg="#333333",
                font=("Helvetica", 9, "bold"),
                wraplength=120,
                padx=6,
                pady=3,
            )
        return self._bubble_label

    def _update_bubble(self):
        if not self.state_text:
            if self._bubble_label is not None:
                self._bubble_label.place_forget()
            return
        label = self._bubble_label
        if label is None:
            label = self._ensure_bubble_label()
        if label is None:
            return
        label.configure(text=self.state_text)
        label.place(
            x=self.cx,
            y=self.cy - 50,
            anchor="center",
        )

    def draw(self):
        seq = self._current_sequence()
        frame_index = seq[self._frame_index % len(seq)]
        self._sprite_image = self._load_scaled_frame(
            self.row_index, self._current_asset_index(), frame_index
        )

        label = self._ensure_sprite_label()
        if label is not None:
            label.configure(image=self._sprite_image)
            label.image = self._sprite_image  # type: ignore[attr-defined]
            w = self._sprite_image.width()
            h = self._sprite_image.height()
            label.place(
                x=self.cx - w // 2,
                y=self.cy - h // 2,
                width=w,
                height=h,
            )
        self._update_bubble()
        return self._sprite_image

    def tick(self, dt: float = 0.05):
        self.anim_t += dt
        delay = self._frame_delays.get(self.state, 0.2)
        self._frame_clock += dt
        if self._frame_clock >= delay:
            self._frame_clock = 0.0
            seq = self._current_sequence()
            self._frame_index = (self._frame_index + 1) % max(1, len(seq))
        self.draw()
