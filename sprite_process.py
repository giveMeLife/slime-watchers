#!/usr/bin/env python3
"""Sprite overlay process — spawned by the slime-watchers plugin.

Creates a borderless, always-on-top transparent window with an animated
slime creature. It uses the pixel-art sprite sheet renderer so the visual
behavior stays aligned with the exported sheet.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import select
import socket
import sys

import tkinter as tk

# Add parent dir to path so we can import creature modules.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheet_creature import SheetCreature, SpriteSheetUnavailable
from sprite_sheet import ROW_SLUGS

logger = logging.getLogger(__name__)

WINDOW_W = 160
WINDOW_H = 180
CREATURE_CX = 80
CREATURE_CY = 100
FRAME_MS = 50
DEFAULT_MARGIN = 30
IDLE_TIMEOUT = 45.0


def _configure_macos_overlay(root: tk.Tk):
    """No-op for now.

    Root-cause investigation showed that the known-good transparency test uses
    plain Tk attributes only. Native Cocoa tweaks are intentionally disabled
    until the transparent path is stable in production.
    """
    return None


class SpriteWindow:
    """The main sprite overlay window."""

    def __init__(self, socket_path: str, color: str = None, row_slug: str | None = None):
        self.socket_path = socket_path
        self.color = color
        self.row_slug = row_slug
        self.root = tk.Tk()
        self.root.withdraw()
        self.sock: socket.socket | None = None
        self.conn: socket.socket | None = None
        self.idle_time: float = 0.0
        self.is_sleeping: bool = False
        self._drag_data: dict = {"x": 0, "y": 0}

        self._setup_window()
        self._setup_socket()
        self._setup_input_handlers()
        self._setup_renderer()
        _configure_macos_overlay(self.root)

    def _setup_renderer(self):
        """Create the sheet-based creature renderer."""
        # Use existing root if available (normal run), otherwise None (tests)
        self.canvas = getattr(self, "root", None)
        self.creature = SheetCreature(
            self.canvas,
            CREATURE_CX,
            CREATURE_CY,
            body_color=self.color,
            row_slug=self.row_slug,
        )
        self.row_slug = self.creature.row_slug
        logger.info("slime-watchers: using sheet renderer row=%s", self.row_slug)

    def _setup_window(self):
        # Volvemos al patrón mínimo que sí mostró transparencia en los tests:
        # root Tk directo + atributos Tk puros, sin Toplevel ni Cocoa.
        self.root.title("")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparent", True)
        self.root.attributes("-alpha", 1.0)
        self.root.configure(bg="systemTransparent")

        try:
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            x = screen_w - WINDOW_W - DEFAULT_MARGIN
            y = screen_h - WINDOW_H - DEFAULT_MARGIN - 60
            self.root.geometry(f"{WINDOW_W}x{WINDOW_H}+{x}+{y}")
        except Exception:
            self.root.geometry(f"{WINDOW_W}x{WINDOW_H}")

        self.root.deiconify()
        self.root.update_idletasks()
        self.root.lift()
        self.root.after(0, self.root.lift)
        self.root.after(50, self.root.lift)
        self.root.after(250, self.root.lift)
        self.root.after(1000, self.root.lift)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_socket(self):
        try:
            if os.path.exists(self.socket_path):
                os.unlink(self.socket_path)
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.bind(self.socket_path)
            self.sock.listen(1)
            self.sock.setblocking(False)
        except Exception as e:
            print(f"[creature] Socket setup failed: {e}", file=sys.stderr)
            self.sock = None

    def _setup_input_handlers(self):
        self.root.bind("<Button-1>", self._on_drag_start)
        self.root.bind("<B1-Motion>", self._on_drag_motion)
        self.root.bind("<ButtonRelease-1>", self._on_drag_end)
        self.root.bind("<Button-3>", self._show_context_menu)
        self.root.bind("<Button-2>", self._show_context_menu)

    def _on_drag_start(self, event):
        self._drag_data["x"] = event.x_root
        self._drag_data["y"] = event.y_root

    def _on_drag_motion(self, event):
        dx = event.x_root - self._drag_data["x"]
        dy = event.y_root - self._drag_data["y"]
        x = self.root.winfo_x() + dx
        y = self.root.winfo_y() + dy
        self.root.geometry(f"+{x}+{y}")
        self._drag_data["x"] = event.x_root
        self._drag_data["y"] = event.y_root

    def _on_drag_end(self, event):
        pass

    def _show_context_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="👋 Wave", command=lambda: self._manual_action("wave"))
        menu.add_command(label="💤 Sleep", command=lambda: self._manual_action("sleep"))
        menu.add_command(label="😊 Wake up", command=lambda: self._manual_action("wake"))
        menu.add_separator()
        menu.add_command(label="✕ Quit", command=self._on_close)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _manual_action(self, action: str):
        if action == "wave":
            self.creature.set_state("celebrating", "Hi! 👋")
            self.idle_time = 0
            self.is_sleeping = False
        elif action == "sleep":
            self.creature.set_state("sleeping")
            self.is_sleeping = True
        elif action == "wake":
            self.creature.set_state("idle")
            self.idle_time = 0
            self.is_sleeping = False

    def _poll_socket(self):
        if not self.sock:
            return
        try:
            if self.conn is None:
                readable, _, _ = select.select([self.sock], [], [], 0)
                if readable:
                    self.conn, _ = self.sock.accept()
                    self.conn.setblocking(False)
            if self.conn:
                readable, _, _ = select.select([self.conn], [], [], 0)
                if readable:
                    data = self.conn.recv(4096)
                    if data:
                        self._handle_message(data.decode("utf-8"))
                    else:
                        self.conn.close()
                        self.conn = None
        except (BlockingIOError, ConnectionResetError, OSError):
            pass

    def _handle_message(self, data: str):
        for line in data.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            cmd = msg.get("cmd")
            if cmd == "state":
                self._apply_state(msg.get("state", "idle"), msg.get("text", ""))
            elif cmd == "quit":
                self._on_close()

    def _apply_state(self, state: str, text: str = ""):
        self.idle_time = 0.0
        self.is_sleeping = False
        if state == "working":
            self.creature.set_state("working", text or "Working...")
        elif state == "thinking":
            self.creature.set_state("thinking")
        elif state == "celebrating":
            self.creature.set_state("celebrating", text or "Done!")
        elif state == "sleeping":
            self.creature.set_state("sleeping")
            self.is_sleeping = True
        elif state == "idle":
            if getattr(self.creature, "state", "idle") in ("celebrating",):
                self.root.after(2000, lambda: self.creature.set_state("idle"))
            else:
                self.creature.set_state("idle")
        elif state == "error":
            self.creature.set_state("celebrating", "Oops!")

    def _animation_loop(self):
        try:
            self._poll_socket()
            if self.creature.state == "idle":
                self.idle_time += FRAME_MS / 1000.0
                if self.idle_time > IDLE_TIMEOUT and not self.is_sleeping:
                    self.creature.set_state("sleeping")
                    self.is_sleeping = True
            self.creature.tick(dt=FRAME_MS / 1000.0)
            self.root.after(FRAME_MS, self._animation_loop)
        except tk.TclError:
            pass

    def _on_close(self):
        try:
            if self.conn:
                self.conn.close()
        except Exception:
            pass
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass
        try:
            if os.path.exists(self.socket_path):
                os.unlink(self.socket_path)
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self):
        self.creature.set_state("idle")
        self.root.after(FRAME_MS, self._animation_loop)
        self.root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="Hermes creature sprite")
    parser.add_argument("--socket", required=True, help="Unix socket path")
    parser.add_argument("--color", default=None, help="Body color hex (e.g. #7EC8E3)")
    parser.add_argument("--row", default=None, help="Sprite-sheet row slug to use")
    args = parser.parse_args()

    window = SpriteWindow(socket_path=args.socket, color=args.color, row_slug=args.row)
    window.run()


if __name__ == "__main__":
    main()
