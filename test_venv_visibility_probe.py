#!/usr/bin/env python3
"""Sonda visual para distinguir entre:
1) la ventana del venv no aparece nunca
2) la ventana aparece pero el modo transparente la vuelve invisible
3) el sprite aparece pero queda oculto

Run preferido:
  ~/.hermes/hermes-agent/venv/bin/python3 test_venv_visibility_probe.py
"""

from __future__ import annotations

import sys
import tkinter as tk

from sheet_creature import SheetCreature


WINDOW_W = 220
WINDOW_H = 220
X = 220
Y = 180


def make_label(win: tk.Misc, text: str, bg: str, fg: str = "black"):
    lbl = tk.Label(win, text=text, bg=bg, fg=fg, font=("Helvetica", 14, "bold"), justify="center")
    lbl.place(relx=0.5, rely=0.2, anchor="center")
    return lbl


def main():
    app = tk.Tk()
    app.withdraw()

    info = (
        f"python: {sys.version.split()[0]}\n"
        f"exe: {sys.executable}\n"
        f"tk: {tk.TkVersion}"
    )

    # A) Control opaco: si este no aparece, el problema no es transparencia.
    opaque = tk.Toplevel(app)
    opaque.title("A opaque")
    opaque.geometry(f"{WINDOW_W}x{WINDOW_H}+{X}+{Y}")
    opaque.attributes("-topmost", True)
    opaque.configure(bg="#ffd400")
    make_label(opaque, "A\nOPACA", "#ffd400")
    tk.Label(opaque, text=info, bg="#ffd400", fg="#333333", font=("Helvetica", 9)).place(relx=0.5, rely=0.55, anchor="center")

    # B) Transparente SIN sprite: si esta no aparece pero A sí, el problema es el modo transparente.
    trans = tk.Toplevel(app)
    trans.title("")
    trans.overrideredirect(True)
    trans.attributes("-topmost", True)
    trans.attributes("-transparent", True)
    trans.attributes("-alpha", 1.0)
    trans.configure(bg="systemTransparent")
    trans.geometry(f"{WINDOW_W}x{WINDOW_H}+{X + 260}+{Y}")
    marker = tk.Label(trans, text="B\nTRANSPARENTE\nSIN SPRITE", bg="white", fg="black", font=("Helvetica", 13, "bold"), justify="center")
    marker.place(relx=0.5, rely=0.28, anchor="center")

    # C) Transparente CON sprite: reproduce el caso real.
    sprite = tk.Toplevel(app)
    sprite.title("")
    sprite.overrideredirect(True)
    sprite.attributes("-topmost", True)
    sprite.attributes("-transparent", True)
    sprite.attributes("-alpha", 1.0)
    sprite.configure(bg="systemTransparent")
    sprite.geometry(f"{WINDOW_W}x{WINDOW_H}+{X + 520}+{Y}")
    creature = SheetCreature(sprite, cx=110, cy=125, row_slug="slime1")
    creature.set_state("working", "runtime")

    header = tk.Label(sprite, text="C\nTRANSPARENTE\nCON SPRITE", bg="white", fg="black", font=("Helvetica", 13, "bold"), justify="center")
    header.place(relx=0.5, rely=0.20, anchor="center")

    def tick():
        try:
            creature.tick(0.12)
            sprite.after(120, tick)
        except tk.TclError:
            pass

    for win in (opaque, trans, sprite):
        win.update_idletasks()
        win.lift()
        win.after(0, win.lift)
        win.after(80, win.lift)
        win.after(300, win.lift)

    sprite.after(120, tick)
    app.after(15000, app.destroy)
    app.mainloop()


if __name__ == "__main__":
    main()
