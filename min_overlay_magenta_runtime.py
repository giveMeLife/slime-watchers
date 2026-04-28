#!/usr/bin/env python3
"""Mismo runtime mínimo, pero con magenta detrás para probar transparencia real."""

from __future__ import annotations

import tkinter as tk

from sheet_creature import SheetCreature

BG_X = 260
BG_Y = 180
BG_W = 260
BG_H = 260
OV_W = 160
OV_H = 180


def main():
    app = tk.Tk()
    app.withdraw()

    backdrop = tk.Toplevel(app)
    backdrop.geometry(f"{BG_W}x{BG_H}+{BG_X}+{BG_Y}")
    backdrop.configure(bg="#ff00ff")
    backdrop.attributes("-topmost", True)
    tk.Label(
        backdrop,
        text="MAGENTA TEST",
        bg="#ff00ff",
        fg="white",
        font=("Helvetica", 18, "bold"),
    ).place(relx=0.5, rely=0.5, anchor="center")

    root = tk.Toplevel(app)
    root.title("")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparent", True)
    root.attributes("-alpha", 1.0)
    root.configure(bg="systemTransparent")
    root.geometry(f"{OV_W}x{OV_H}+{BG_X + 50}+{BG_Y + 40}")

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
    root.after(12000, app.destroy)
    app.mainloop()


if __name__ == "__main__":
    main()
