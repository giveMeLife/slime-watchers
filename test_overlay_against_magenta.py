#!/usr/bin/env python3
"""Prueba definitiva de transparencia contra fondo magenta.

Abre dos ventanas:
1) una base magenta opaca
2) encima, una ventana overlay con la misma configuración del plugin

Si la transparencia funciona, alrededor del sprite vas a ver MAGENTA.
Si falla, vas a ver NEGRO o una caja oscura.

Run:
  python3 test_overlay_against_magenta.py
"""

from __future__ import annotations

import tkinter as tk

from sheet_creature import SheetCreature

BG_X = 240
BG_Y = 180
BG_W = 260
BG_H = 260
OV_W = 160
OV_H = 180


def main():
    app = tk.Tk()
    app.withdraw()

    backdrop = tk.Toplevel(app)
    backdrop.title("Backdrop")
    backdrop.geometry(f"{BG_W}x{BG_H}+{BG_X}+{BG_Y}")
    backdrop.configure(bg="#ff00ff")
    backdrop.attributes("-topmost", True)
    tk.Label(
        backdrop,
        text="SI EL OVERLAY ES TRANSPARENTE,\nTENÉS QUE VER ESTE MAGENTA\nALREDEDOR DEL SPRITE.",
        bg="#ff00ff",
        fg="white",
        font=("Helvetica", 14, "bold"),
        justify="center",
    ).place(relx=0.5, rely=0.5, anchor="center")

    overlay = tk.Toplevel(app)
    overlay.title("")
    overlay.overrideredirect(True)
    overlay.attributes("-topmost", True)
    overlay.attributes("-transparent", True)
    overlay.attributes("-alpha", 1.0)
    overlay.configure(bg="systemTransparent")
    overlay.geometry(f"{OV_W}x{OV_H}+{BG_X + 50}+{BG_Y + 40}")

    creature = SheetCreature(overlay, cx=80, cy=95, row_slug="slime1")
    creature.set_state("working", "runtime")

    def tick():
        creature.tick(0.12)
        overlay.after(120, tick)

    overlay.after(120, tick)
    overlay.after(12000, app.destroy)
    app.mainloop()


if __name__ == "__main__":
    main()
