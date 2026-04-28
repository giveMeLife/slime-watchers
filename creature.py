"""Slime creature drawing and animation logic.

All rendering uses tkinter Canvas primitives — no external images needed.
The creature is a cute slime (RPG-style) with a dome-shaped body, big eyes,
and a flat base. It animates differently based on state.

Color is randomized per session via the body_color parameter.
"""

from __future__ import annotations

import colorsys
import math
import random
import tkinter as tk
from typing import Any, Dict, List, Optional

# ── Default palette ─────────────────────────────────────────────────────────
# One is picked randomly per session if no body_color is given
SLIME_COLORS = [
    "#7EC8E3",  # Sky blue
    "#95E1D3",  # Mint green
    "#F38181",  # Coral red
    "#AA96DA",  # Lavender
    "#FCE38A",  # Soft yellow
    "#A8E6CF",  # Pastel green
    "#FFB7B2",  # Peach
    "#B5EAD7",  # Seafoam
    "#C7CEEA",  # Periwinkle
    "#FF9AA2",  # Rose
    "#E2F0CB",  # Lime cream
    "#FFD1DC",  # Pink
    "#70C1B3",  # Teal
    "#F67280",  # Salmon
    "#355C7D",  # Steel blue
]

# ── Static colors ───────────────────────────────────────────────────────────
EYE_WHITE = "#FFFFFF"
PUPIL = "#2C3E50"
CHEEK = "#FFB6C1"
MOUTH_COLOR = "#E74C3C"
BUBBLE_BG = "#FFFFFF"
BUBBLE_BORDER = "#CCCCCC"
BUBBLE_TEXT = "#333333"


def _darken(hex_color: str, factor: float = 0.7) -> str:
    """Darken a hex color by a factor (0.0 = black, 1.0 = unchanged)."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r, g, b = int(r * factor), int(g * factor), int(b * factor)
    return f"#{r:02x}{g:02x}{b:02x}"


def _lighten(hex_color: str, factor: float = 0.3) -> str:
    """Lighten a hex color toward white."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = min(255, int(r + (255 - r) * factor))
    g = min(255, int(g + (255 - g) * factor))
    b = min(255, int(b + (255 - b) * factor))
    return f"#{r:02x}{g:02x}{b:02x}"


class Creature:
    """A drawable animated slime on a tkinter Canvas.

    Parameters
    ----------
    canvas : tk.Canvas
        The canvas to draw on.
    cx, cy : int
        Center position of the slime's body on the canvas.
    body_color : str or None
        Hex color for the body. If None, picks randomly from SLIME_COLORS.
    """

    def __init__(self, canvas: tk.Canvas, cx: int = 70, cy: int = 95,
                 body_color: str = None):
        self.canvas = canvas
        self.cx = cx
        self.cy = cy

        # Color
        self.body_fill = body_color or random.choice(SLIME_COLORS)
        self.body_outline = _darken(self.body_fill, 0.6)
        self.body_dark = _darken(self.body_fill, 0.75)
        self.body_light = _lighten(self.body_fill, 0.4)
        self.body_highlight = _lighten(self.body_fill, 0.65)

        # Animation clock
        self.anim_t: float = 0.0

        # State machine
        self.state: str = "idle"
        self.state_text: str = ""

        # Body deformation
        self.body_squash: float = 1.0   # Horizontal stretch
        self.body_stretch: float = 1.0  # Vertical stretch
        self.body_dy: float = 0.0

        # Eyes
        self.eye_open: float = 1.0
        self.blink_timer: float = random.uniform(2.0, 5.0)
        self.is_blinking: bool = False
        self.blink_frame: int = 0
        self.pupil_dx: float = 0.0
        self.pupil_dy: float = 0.0

        # Arms
        self.arm_angle: float = 0.0
        self.arm_wave_amp: float = 0.0

        # Mouth
        self.mouth_open: float = 0.0

        # Celebration
        self.celebrate_jump: float = 0.0
        self.particles: List[Dict[str, Any]] = []

        # Sleeping
        self.zzz_phase: float = 0.0

        # Speech / thought bubbles
        self.speech_text: str = ""
        self.speech_opacity: float = 0.0
        self.thought_dots: int = 0
        self.thought_opacity: float = 0.0

        # Canvas item IDs
        self._items: List[int] = []

    # ── State control ───────────────────────────────────────────────────────

    def set_state(self, state: str, text: str = ""):
        old = self.state
        self.state = state
        self.state_text = text

        if state == "working":
            self.speech_text = text or "Working..."
            self.speech_opacity = 1.0
            self.thought_opacity = 0.0
            self.arm_wave_amp = 1.0
        elif state == "thinking":
            self.speech_text = ""
            self.thought_dots = 0
            self.thought_opacity = 1.0
            self.speech_opacity = 0.0
        elif state == "celebrating":
            self.speech_text = text or "Done!"
            self.speech_opacity = 1.0
            self.thought_opacity = 0.0
            self._spawn_particles()
        elif state == "sleeping":
            self.speech_text = ""
            self.speech_opacity = 0.0
            self.thought_opacity = 0.0
            self.zzz_phase = 0.0
        elif state == "idle":
            if old == "celebrating":
                pass  # Keep text briefly (opacity fades)
            else:
                self.speech_text = ""
            self.speech_opacity = 0.0 if old != "celebrating" else self.speech_opacity
            self.thought_opacity = 0.0
            self.thought_dots = 0
            self.arm_wave_amp = 0.0

    # ── Drawing helpers ─────────────────────────────────────────────────────

    def _clear(self):
        for item_id in self._items:
            self.canvas.delete(item_id)
        self._items.clear()

    def _oval(self, x1, y1, x2, y2, **kw) -> int:
        item = self.canvas.create_oval(x1, y1, x2, y2, **kw)
        self._items.append(item)
        return item

    def _rect(self, x1, y1, x2, y2, **kw) -> int:
        item = self.canvas.create_rectangle(x1, y1, x2, y2, **kw)
        self._items.append(item)
        return item

    def _poly(self, *coords, **kw) -> int:
        item = self.canvas.create_polygon(*coords, **kw)
        self._items.append(item)
        return item

    def _line(self, *coords, **kw) -> int:
        item = self.canvas.create_line(*coords, **kw)
        self._items.append(item)
        return item

    def _text(self, x, y, **kw) -> int:
        item = self.canvas.create_text(x, y, **kw)
        self._items.append(item)
        return item

    def _arc(self, x1, y1, x2, y2, **kw) -> int:
        item = self.canvas.create_arc(x1, y1, x2, y2, **kw)
        self._items.append(item)
        return item

    # ── Main draw ───────────────────────────────────────────────────────────

    def draw(self):
        self._clear()
        self._draw_zzz()
        self._draw_speech_bubble()
        self._draw_thought_bubble()
        self._draw_shadow()
        self._draw_body()
        self._draw_highlight()
        self._draw_arms()
        self._draw_face()
        self._draw_cheeks()
        self._draw_particles()

    # ── Shadow ──────────────────────────────────────────────────────────────

    def _draw_shadow(self):
        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy
        # Shadow ellipse below the flat base
        base_y = cy + 28
        self._oval(cx - 22, base_y - 2, cx + 22, base_y + 4,
                   fill="#D0D0D0", outline="")

    # ── Body (slime shape: dome top + flat bottom) ──────────────────────────

    def _draw_body(self):
        sq = self.body_squash
        st = self.body_stretch
        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy

        # Base ellipse (wider, shorter — the flat bottom of the slime)
        bw = int(32 * sq)
        bh = int(12 * st)
        base_cy = cy + 20
        self._oval(cx - bw, base_cy - bh, cx + bw, base_cy + bh,
                   fill=self.body_fill, outline=self.body_outline, width=2)

        # Main dome (the round top)
        dw = int(28 * sq)
        dh = int(30 * st)
        dome_cy = cy - 5
        self._oval(cx - dw, dome_cy - dh, cx + dw, dome_cy + dh,
                   fill=self.body_fill, outline=self.body_outline, width=2)

        # Transition fill: overlap area between dome and base to hide the seam
        overlap_y = dome_cy + dh - 8
        self._oval(cx - dw + 2, overlap_y - 10, cx + dw - 2, overlap_y + 12,
                   fill=self.body_fill, outline="")

        # Bottom fill to connect base to dome smoothly
        mid_y = (dome_cy + dh + base_cy - bh) // 2
        self._rect(cx - bw + 4, mid_y - 2, cx + bw - 4, base_cy - bh + 2,
                   fill=self.body_fill, outline="")

    # ── Highlight (3D shine on the dome) ────────────────────────────────────

    def _draw_highlight(self):
        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy

        # Main highlight (upper-left of dome)
        hx = cx - 10
        hy = cy - 22
        self._oval(hx - 7, hy - 5, hx + 7, hy + 5,
                   fill=self.body_highlight, outline="")

        # Small specular dot
        self._oval(hx - 2, hy - 2, hx + 2, hy + 2,
                   fill="#FFFFFF", outline="")

    # ── Arms ────────────────────────────────────────────────────────────────

    def _draw_arms(self):
        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy
        angle = self.arm_angle
        amp = max(0.2, self.arm_wave_amp)

        # Left arm
        la_x = cx - 26
        la_y = cy + 8
        la_dx = int(-10 * amp)
        la_dy = int(10 + 6 * amp * math.sin(angle))
        self._line(la_x, la_y, la_x + la_dx, la_y + la_dy,
                   fill=self.body_dark, width=3, capstyle="round")

        # Right arm
        ra_x = cx + 26
        ra_y = cy + 8
        ra_dx = int(10 * amp)
        ra_dy = int(10 + 6 * amp * math.sin(angle + math.pi))
        self._line(ra_x, ra_y, ra_x + ra_dx, ra_y + ra_dy,
                   fill=self.body_dark, width=3, capstyle="round")

    # ── Face ────────────────────────────────────────────────────────────────

    def _draw_face(self):
        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy
        eye_y = cy - 8

        lx, rx_eye = cx - 10, cx + 10

        if self.is_blinking:
            # Closed eyes — curved lines (happy squint)
            self._arc(lx - 5, eye_y - 3, lx + 5, eye_y + 3,
                      start=200, extent=140, style="arc",
                      outline=PUPIL, width=2)
            self._arc(rx_eye - 5, eye_y - 3, rx_eye + 5, eye_y + 3,
                      start=200, extent=140, style="arc",
                      outline=PUPIL, width=2)
        else:
            open_factor = self.eye_open
            ey = max(1, int(7 * open_factor))

            # Eye whites
            self._oval(lx - 6, eye_y - ey, lx + 6, eye_y + ey,
                       fill=EYE_WHITE, outline=PUPIL, width=1)
            self._oval(rx_eye - 6, eye_y - ey, rx_eye + 6, eye_y + ey,
                       fill=EYE_WHITE, outline=PUPIL, width=1)

            # Pupils
            pr = 3
            pdx = self.pupil_dx
            pdy = self.pupil_dy
            self._oval(lx + pdx - pr, eye_y + pdy - pr,
                       lx + pdx + pr, eye_y + pdy + pr,
                       fill=PUPIL, outline="")
            self._oval(rx_eye + pdx - pr, eye_y + pdy - pr,
                       rx_eye + pdx + pr, eye_y + pdy + pr,
                       fill=PUPIL, outline="")

            # Pupil highlights
            self._oval(lx + pdx - 1, eye_y + pdy - 2,
                       lx + pdx + 1, eye_y + pdy,
                       fill=EYE_WHITE, outline="")
            self._oval(rx_eye + pdx - 1, eye_y + pdy - 2,
                       rx_eye + pdx + 1, eye_y + pdy,
                       fill=EYE_WHITE, outline="")

        # Mouth
        mouth_y = cy + 6
        if self.state == "sleeping":
            self._line(cx - 3, mouth_y, cx + 3, mouth_y,
                       fill=MOUTH_COLOR, width=1, capstyle="round")
        elif self.mouth_open > 0.1:
            mo = self.mouth_open
            mh = int(2 + 4 * mo)
            mw = int(3 + 2 * mo)
            self._oval(cx - mw, mouth_y - mh // 2, cx + mw, mouth_y + mh // 2,
                       fill=MOUTH_COLOR, outline=MOUTH_COLOR, width=1)
        else:
            self._arc(cx - 5, mouth_y - 2, cx + 5, mouth_y + 4,
                      start=200, extent=140,
                      style="arc", outline=MOUTH_COLOR, width=2)

    # ── Cheeks ──────────────────────────────────────────────────────────────

    def _draw_cheeks(self):
        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy
        cheek_y = cy + 1
        self._oval(cx - 22, cheek_y - 3, cx - 13, cheek_y + 3,
                   fill=CHEEK, outline="")
        self._oval(cx + 13, cheek_y - 3, cx + 22, cheek_y + 3,
                   fill=CHEEK, outline="")

    # ── Speech bubble ───────────────────────────────────────────────────────

    def _draw_speech_bubble(self):
        if self.speech_opacity <= 0.01 or not self.speech_text:
            return

        dy = self.body_dy + self.celebrate_jump
        cx, cy = self.cx, self.cy + dy

        text = self.speech_text
        if len(text) > 18:
            text = text[:16] + ".."

        bx = cx
        by = cy - 55
        tw = max(40, len(text) * 7 + 16)
        th = 22

        x1, y1 = bx - tw // 2, by - th // 2
        x2, y2 = bx + tw // 2, by + th // 2

        self._rect(x1, y1, x2, y2,
                   fill=BUBBLE_BG, outline=BUBBLE_BORDER, width=1)
        self._poly(bx - 5, y2, bx + 5, y2, bx, y2 + 8,
                   fill=BUBBLE_BG, outline=BUBBLE_BORDER, width=1)
        self._line(bx - 4, y2, bx + 4, y2, fill=BUBBLE_BG, width=2)
        self._text(bx, by, text=text,
                   fill=BUBBLE_TEXT, font=("Helvetica", 9, "bold"))

    # ── Thought bubble ──────────────────────────────────────────────────────

    def _draw_thought_bubble(self):
        if self.thought_opacity <= 0.01:
            return

        dy = self.body_dy
        cx, cy = self.cx, self.cy + dy

        for i in range(3):
            sx = cx + 14 + i * 7
            sy = cy - 40 - i * 6
            r = 2 + i
            self._oval(sx - r, sy - r, sx + r, sy + r,
                       fill="#FFFFFF", outline=BUBBLE_BORDER, width=1)

        cloud_x = cx + 28
        cloud_y = cy - 60
        cw, ch = 46, 22

        self._oval(cloud_x - cw // 2, cloud_y - ch // 2,
                   cloud_x + cw // 2, cloud_y + ch // 2,
                   fill=BUBBLE_BG, outline=BUBBLE_BORDER, width=1)

        dot_count = self.thought_dots
        for i in range(min(dot_count, 3)):
            dx = cloud_x - 10 + i * 10
            self._oval(dx - 2, cloud_y - 2, dx + 2, cloud_y + 2,
                       fill=BUBBLE_TEXT, outline="")

    # ── Zzz ─────────────────────────────────────────────────────────────────

    def _draw_zzz(self):
        if self.state != "sleeping":
            return

        dy = self.body_dy
        cx, cy = self.cx, self.cy + dy
        phase = self.zzz_phase

        for i in range(3):
            zz_y = cy - 38 - i * 13 - (phase * 3) % 13
            zz_x = cx + 18 + i * 6 + math.sin(phase + i) * 3
            size = 7 + i * 2
            opacity = max(0.0, 1.0 - i * 0.25)
            if opacity > 0.3:
                self._text(int(zz_x), int(zz_y),
                           text="z", fill=self.body_dark,
                           font=("Helvetica", size, "bold"))

    # ── Celebration particles ───────────────────────────────────────────────

    def _spawn_particles(self):
        self.particles.clear()
        colors = [self.body_fill, self.body_light, "#FFEAA7",
                  "#DDA0DD", "#FF8C42", "#4ECDC4"]
        for _ in range(12):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1.5, 4.0)
            self.particles.append({
                "x": float(self.cx),
                "y": float(self.cy - 15),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 2.0,
                "color": random.choice(colors),
                "life": 1.0,
                "size": random.randint(2, 4),
            })

    def _draw_particles(self):
        for p in self.particles:
            if p["life"] <= 0:
                continue
            x, y = int(p["x"]), int(p["y"])
            s = p["size"]
            self._oval(x - s, y - s, x + s, y + s,
                       fill=p["color"], outline="")

    # ── Animation tick ──────────────────────────────────────────────────────

    def tick(self, dt: float = 0.05):
        self.anim_t += dt

        if self.state == "idle":
            self._anim_idle(dt)
        elif self.state == "working":
            self._anim_working(dt)
        elif self.state == "thinking":
            self._anim_thinking(dt)
        elif self.state == "celebrating":
            self._anim_celebrating(dt)
        elif self.state == "sleeping":
            self._anim_sleeping(dt)

        if self.state != "sleeping":
            self._anim_blink(dt)

        # Pupil micro-wander
        self.pupil_dx = math.sin(self.anim_t * 0.7) * 1.5
        self.pupil_dy = math.cos(self.anim_t * 0.5) * 0.8

        # Particles
        for p in self.particles:
            if p["life"] <= 0:
                continue
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.1
            p["life"] -= dt * 0.8

        self.draw()

    def _anim_idle(self, dt: float):
        # Gentle slime breathing: slight horizontal stretch + vertical bob
        breath = math.sin(self.anim_t * 1.5)
        self.body_squash = 1.0 + breath * 0.03
        self.body_stretch = 1.0 - breath * 0.02
        self.body_dy = breath * 1.5
        self.arm_angle = self.anim_t * 0.3
        self.arm_wave_amp = max(0.0, self.arm_wave_amp - dt * 2)
        self.mouth_open = 0.0
        self.eye_open = 1.0
        if self.speech_opacity > 0:
            self.speech_opacity = max(0, self.speech_opacity - dt * 0.5)

    def _anim_working(self, dt: float):
        # Bouncy + arm waving
        bounce = abs(math.sin(self.anim_t * 4.0))
        self.body_squash = 1.0 + bounce * 0.06
        self.body_stretch = 1.0 - bounce * 0.04
        self.body_dy = -bounce * 4
        self.arm_angle = self.anim_t * 6.0
        self.arm_wave_amp = 1.0
        self.mouth_open = 0.3 + bounce * 0.3

    def _anim_thinking(self, dt: float):
        # Gentle sway + squint
        self.body_dy = math.sin(self.anim_t * 1.2) * 1.0
        self.body_squash = 1.0
        self.body_stretch = 1.0
        self.arm_angle = self.anim_t * 0.3
        self.arm_wave_amp = 0.0
        self.eye_open = 0.5
        self.mouth_open = 0.0
        self.thought_dots = int(self.anim_t / 0.8) % 4

    def _anim_celebrating(self, dt: float):
        # Jump + squash/stretch
        jump_cycle = (self.anim_t * 3.0) % (2 * math.pi)
        jump_phase = math.sin(jump_cycle)
        self.celebrate_jump = -abs(jump_phase) * 15
        self.body_squash = 1.0 + abs(jump_phase) * 0.1
        self.body_stretch = 1.0 - abs(jump_phase) * 0.06
        self.arm_angle = self.anim_t * 8.0
        self.arm_wave_amp = 1.0
        self.mouth_open = 0.8
        self.eye_open = 1.2
        if self.anim_t > 3.0:
            self.speech_opacity = max(0, self.speech_opacity - dt * 0.3)

    def _anim_sleeping(self, dt: float):
        # Very slow breathing
        breath = math.sin(self.anim_t * 0.6)
        self.body_squash = 1.0 + breath * 0.02
        self.body_stretch = 1.0 - breath * 0.015
        self.body_dy = breath * 1.0
        self.arm_angle = 0.0
        self.arm_wave_amp = 0.0
        self.eye_open = 0.0
        self.mouth_open = 0.0
        self.celebrate_jump = 0.0
        self.zzz_phase += dt

    def _anim_blink(self, dt: float):
        if self.is_blinking:
            self.blink_frame += 1
            if self.blink_frame >= 4:
                self.is_blinking = False
                self.blink_frame = 0
                self.blink_timer = random.uniform(2.0, 5.0)
        else:
            self.blink_timer -= dt
            if self.blink_timer <= 0:
                self.is_blinking = True
                self.blink_frame = 0
