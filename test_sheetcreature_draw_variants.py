#!/usr/bin/env python3
"""Aísla el problema dentro de SheetCreature.draw().

Run:
  python3 test_sheetcreature_draw_variants.py

Luego mandame la captura y yo la analizo.
"""

from __future__ import annotations

import tkinter as tk

from sheet_creature import SheetCreature
from sprite_sheet import ROW_SLUGS

WINDOW_W = 900
WINDOW_H = 320
ROW_SLUG = "slime1"


def title(root: tk.Tk, x: int, text: str, sub: str = ""):
    tk.Label(root, text=text, bg="white", fg="black", font=("Helvetica", 11, "bold")).place(x=x, y=20)
    if sub:
        tk.Label(root, text=sub, bg="white", fg="#333333", font=("Helvetica", 9)).place(x=x, y=42)


def main():
    root = tk.Tk()
    root.title("SheetCreature Draw Variants")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparent", True)
    root.attributes("-alpha", 1.0)
    root.configure(bg="systemTransparent")
    root.geometry(f"{WINDOW_W}x{WINDOW_H}+160+180")

    # 1) draw() en idle
    c1 = SheetCreature(root, cx=110, cy=150, row_slug=ROW_SLUG)
    c1._display_scale = 1
    c1.set_state("idle")
    c1.draw()
    title(root, 40, "A: draw() idle", "sin bubble")

    # 2) draw() en working SIN texto (bubble vacía)
    c2 = SheetCreature(root, cx=300, cy=150, row_slug=ROW_SLUG)
    c2._display_scale = 1
    c2.set_state("working", "")
    c2.state_text = ""
    c2.draw()
    title(root, 220, "B: draw() working", "bubble forzada a vacía")

    # 3) draw() en working con bubble real
    c3 = SheetCreature(root, cx=500, cy=150, row_slug=ROW_SLUG)
    c3._display_scale = 1
    c3.set_state("working", "runtime")
    c3.draw()
    title(root, 430, "C: draw() working", "con bubble")

    # 4) draw() idle pero usando otra instancia y redibujando
    c4 = SheetCreature(root, cx=710, cy=150, row_slug=ROW_SLUG)
    c4._display_scale = 1
    c4.set_state("idle")
    c4.draw()
    c4.draw()
    title(root, 640, "D: draw() idle x2", "mismo widget, 2 draws")

    root.after(12000, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
