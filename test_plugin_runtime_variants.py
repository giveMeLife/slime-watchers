#!/usr/bin/env python3
"""Diagnóstico fino del overlay real.

Compara el camino que SABEMOS que funciona contra el camino exacto del plugin.
Decime cuáles paneles se ven bien y cuáles salen con fondo negro.

Run:
  python3 test_plugin_runtime_variants.py
"""

from __future__ import annotations

import tkinter as tk

from sheet_creature import CraftPixAtlas, SheetCreature
from sprite_sheet import ASSET_NAMES, CELL_SIZE, ROW_SLUGS

WINDOW_W = 760
WINDOW_H = 260
ROW_SLUG = "slime1"
ASSET_NAME = "Idle"
FRAME_INDEX = 0


def baseline_direct(root: tk.Tk) -> tk.PhotoImage:
    atlas = CraftPixAtlas(root)
    row_index = ROW_SLUGS.index(ROW_SLUG)
    asset_index = ASSET_NAMES.index(ASSET_NAME)
    strip = atlas.strip(row_index, asset_index)
    frame = tk.PhotoImage(master=root, width=CELL_SIZE, height=CELL_SIZE)
    x0 = FRAME_INDEX * CELL_SIZE
    frame.tk.call(str(frame), "copy", str(strip), "-from", x0, 0, x0 + CELL_SIZE, CELL_SIZE)
    return frame


def atlas_frame(root: tk.Tk) -> tk.PhotoImage:
    atlas = CraftPixAtlas(root)
    row_index = ROW_SLUGS.index(ROW_SLUG)
    asset_index = ASSET_NAMES.index(ASSET_NAME)
    return atlas.frame(row_index, asset_index, FRAME_INDEX)


def sheet_scaled(root: tk.Tk, scale: int) -> tk.PhotoImage:
    creature = SheetCreature(root, cx=0, cy=0, row_slug=ROW_SLUG)
    creature._display_scale = scale
    row_index = ROW_SLUGS.index(ROW_SLUG)
    asset_index = ASSET_NAMES.index(ASSET_NAME)
    return creature._load_scaled_frame(row_index, asset_index, FRAME_INDEX)


def place_panel(root: tk.Tk, x: int, title: str, image: tk.PhotoImage, subtitle: str = ""):
    lbl = tk.Label(
        root,
        image=image,
        bd=0,
        highlightthickness=0,
        borderwidth=0,
        relief="flat",
        bg="systemTransparent",
    )
    lbl.image = image
    lbl.place(x=x, y=70, width=image.width(), height=image.height())

    title_lbl = tk.Label(root, text=title, bg="white", fg="black", font=("Helvetica", 11, "bold"))
    title_lbl.place(x=x - 10, y=24)

    if subtitle:
        sub_lbl = tk.Label(root, text=subtitle, bg="white", fg="#333333", font=("Helvetica", 9))
        sub_lbl.place(x=x - 10, y=44)

    return lbl, title_lbl


def main():
    root = tk.Tk()
    root.title("Plugin Runtime Variants")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparent", True)
    root.attributes("-alpha", 1.0)
    root.configure(bg="systemTransparent")
    root.geometry(f"{WINDOW_W}x{WINDOW_H}+180+180")

    keepalive = []

    img1 = baseline_direct(root)
    keepalive.append(place_panel(root, 30, "A: baseline directa", img1, "igual al test que funcionó"))

    img2 = atlas_frame(root)
    keepalive.append(place_panel(root, 190, "B: CraftPixAtlas.frame", img2, "mismo crop que usa el plugin"))

    img3 = sheet_scaled(root, 1)
    keepalive.append(place_panel(root, 350, "C: SheetCreature x1", img3, f"{img3.width()}x{img3.height()}"))

    img4 = sheet_scaled(root, 2)
    keepalive.append(place_panel(root, 510, "D: SheetCreature x2", img4, f"{img4.width()}x{img4.height()}"))

    creature = SheetCreature(root, cx=680, cy=120, row_slug=ROW_SLUG)
    creature._display_scale = 1
    creature.set_state("working", "runtime")
    creature.draw()

    note = tk.Label(
        root,
        text="E: instancia real del plugin → derecha",
        bg="white",
        fg="black",
        font=("Helvetica", 11, "bold"),
    )
    note.place(x=600, y=24)
    keepalive.append((note, creature))

    root.after(12000, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
