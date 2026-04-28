#!/usr/bin/env python3
"""Versión mínima del runtime real, sin socket ni extras.

Objetivo: reproducir exactamente el overlay que debería funcionar con el mismo
patrón base que sí funcionó en los tests.
"""

from __future__ import annotations

import tkinter as tk

from sheet_creature import SheetCreature

WINDOW_W = 160
WINDOW_H = 180
DEFAULT_MARGIN = 30


def main():
    root = tk.Tk()
    root.title("")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparent", True)
    root.attributes("-alpha", 1.0)
    root.configure(bg="systemTransparent")

    try:
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = screen_w - WINDOW_W - DEFAULT_MARGIN
        y = screen_h - WINDOW_H - DEFAULT_MARGIN - 60
        root.geometry(f"{WINDOW_W}x{WINDOW_H}+{x}+{y}")
    except Exception:
        root.geometry(f"{WINDOW_W}x{WINDOW_H}")

    creature = SheetCreature(root, cx=80, cy=95, row_slug="slime1")
    creature.set_state("working", "runtime")

    def tick():
        creature.tick(0.12)
        root.after(120, tick)

    root.update_idletasks()
    root.lift()
    root.after(0, root.lift)
    root.after(50, root.lift)
    root.after(250, root.lift)
    root.after(1000, root.lift)
    root.after(120, tick)
    root.after(12000, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
