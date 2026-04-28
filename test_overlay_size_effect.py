#!/usr/bin/env python3
"""Compara si el tamaño de la ventana overlay afecta la transparencia real.

Abre dos pares backdrop+overlay:
- A: overlay chico (160x180)
- B: overlay grande (500x300)

Si la transparencia funciona, debe verse magenta alrededor del sprite.
"""

from __future__ import annotations

import tkinter as tk

from sheet_creature import SheetCreature


def make_pair(app: tk.Tk, *, label: str, bg_x: int, bg_y: int, bg_w: int, bg_h: int, ov_w: int, ov_h: int):
    backdrop = tk.Toplevel(app)
    backdrop.title(label)
    backdrop.geometry(f"{bg_w}x{bg_h}+{bg_x}+{bg_y}")
    backdrop.configure(bg="#ff00ff")
    backdrop.attributes("-topmost", True)
    tk.Label(
        backdrop,
        text=f"{label}\nMAGENTA",
        bg="#ff00ff",
        fg="white",
        font=("Helvetica", 16, "bold"),
        justify="center",
    ).place(relx=0.5, rely=0.5, anchor="center")

    root = tk.Toplevel(app)
    root.title("")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-transparent", True)
    root.attributes("-alpha", 1.0)
    root.configure(bg="systemTransparent")
    root.geometry(f"{ov_w}x{ov_h}+{bg_x + (bg_w - ov_w)//2}+{bg_y + (bg_h - ov_h)//2}")

    creature = SheetCreature(root, cx=ov_w // 2, cy=ov_h // 2 + 5, row_slug="slime1")
    creature.set_state("working", label)

    def tick():
        try:
            creature.tick(0.12)
            root.after(120, tick)
        except tk.TclError:
            pass

    root.update_idletasks()
    root.lift()
    root.after(0, root.lift)
    root.after(50, root.lift)
    root.after(250, root.lift)
    root.after(1000, root.lift)
    root.after(120, tick)

    return backdrop, root, creature


def main():
    app = tk.Tk()
    app.withdraw()

    keepalive = []
    keepalive.append(make_pair(app, label="A chico 160x180", bg_x=80, bg_y=180, bg_w=280, bg_h=280, ov_w=160, ov_h=180))
    keepalive.append(make_pair(app, label="B grande 500x300", bg_x=430, bg_y=140, bg_w=560, bg_h=380, ov_w=500, ov_h=300))

    app.after(15000, app.destroy)
    app.mainloop()


if __name__ == "__main__":
    main()
