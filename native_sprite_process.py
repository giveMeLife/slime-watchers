#!/usr/bin/env python3
"""Native macOS sprite overlay process for Hermes.

Uses AppKit/PyObjC instead of Tk so the sprite window gets real macOS
transparency. It listens on a Unix socket for JSON commands:
  {"cmd":"state","state":"working","text":"terminal"}
  {"cmd":"quit"}
"""

from __future__ import annotations

import argparse
import json
import os
import select
import socket
import sys

import AppKit
import objc
from Foundation import NSMakeRect, NSObject, NSTimer

from sprite_sheet import ASSET_NAMES, CELL_SIZE, FRAME_COUNT, ROW_SLUGS, STATE_TO_ASSET, STATE_TO_SEQUENCE, resolve_asset_path

WINDOW_W = 180
WINDOW_H = 240
DEFAULT_SIDE_MARGIN = 30
DEFAULT_BOTTOM_MARGIN = 28
FRAME_MS = 80
IDLE_TIMEOUT = 45.0
DISPLAY_SCALE = 2
FRAME_DELAYS = {
    "idle": 0.55,
    "working": 0.08,
    "thinking": 0.14,
    "celebrating": 0.10,
    "sleeping": 0.95,
    "error": 0.08,
}


class TrackingView(AppKit.NSView):
    def mouseDown_(self, event):
        window = self.window()
        if window is not None:
            window.performWindowDragWithEvent_(event)


class TimerTarget(NSObject):
    def initWithCallback_(self, callback):
        self = objc.super(TimerTarget, self).init()
        if self is None:
            return None
        self.callback = callback
        return self

    def fire_(self, _timer):
        self.callback()


def cgimage_from_nsimage(nsimage):
    data = nsimage.TIFFRepresentation()
    if data is None:
        raise RuntimeError("Could not get TIFF representation from NSImage")
    rep = AppKit.NSBitmapImageRep.imageRepWithData_(data)
    if rep is None:
        raise RuntimeError("Could not create NSBitmapImageRep from NSImage")
    return rep.CGImage()


def clear_background(view):
    view.setWantsLayer_(True)
    layer = view.layer()
    if layer is not None:
        try:
            layer.setBackgroundColor_(AppKit.NSColor.clearColor().CGColor())
        except Exception:
            pass
    return layer


class NativeSpriteOverlay:
    def __init__(self, socket_path: str | None, row_slug: str | None = None, color: str | None = None, demo_mode: bool = False):
        self.socket_path = socket_path
        self.demo_mode = demo_mode
        self.row_slug = row_slug if row_slug in ROW_SLUGS else ROW_SLUGS[0]
        self.color = color
        self.row_index = ROW_SLUGS.index(self.row_slug)
        self.state = "idle"
        self.state_text = ""
        self.frame_index = 0
        self.frame_clock = 0.0
        self.idle_time = 0.0
        self.is_sleeping = False
        self._strip_cache = {}
        self._frames_cache = {}
        self.sock: socket.socket | None = None
        self.conn: socket.socket | None = None

        self.app = AppKit.NSApplication.sharedApplication()
        self.app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)
        self._build_window()
        self._place_bottom_right()
        self._setup_socket()
        self._apply_state("idle", "")

    def _place_bottom_right(self):
        screen = AppKit.NSScreen.mainScreen()
        frame = screen.visibleFrame()
        x = frame.origin.x + frame.size.width - WINDOW_W - DEFAULT_SIDE_MARGIN
        y = frame.origin.y + DEFAULT_BOTTOM_MARGIN
        self.window.setFrameOrigin_((x, y))

    def _build_window(self):
        self.window = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, WINDOW_W, WINDOW_H),
            AppKit.NSWindowStyleMaskBorderless,
            AppKit.NSBackingStoreBuffered,
            False,
        )
        self.window.setOpaque_(False)
        self.window.setBackgroundColor_(AppKit.NSColor.clearColor())
        self.window.setHasShadow_(False)
        self.window.setLevel_(AppKit.NSStatusWindowLevel)
        self.window.setIgnoresMouseEvents_(False)
        self.window.setMovableByWindowBackground_(True)
        self.window.setCollectionBehavior_(
            AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
            | AppKit.NSWindowCollectionBehaviorStationary
            | AppKit.NSWindowCollectionBehaviorIgnoresCycle
        )

        self.view = TrackingView.alloc().initWithFrame_(NSMakeRect(0, 0, WINDOW_W, WINDOW_H))
        clear_background(self.view)
        self.window.setContentView_(self.view)

        self._build_message_box()

        self.image_view = AppKit.NSImageView.alloc().initWithFrame_(NSMakeRect(26, 44, 128, 128))
        self.image_view.setImageScaling_(AppKit.NSImageScaleAxesIndependently)
        self.image_view.setImageAlignment_(AppKit.NSImageAlignCenter)
        self.view.addSubview_(self.image_view)
        self.view.addSubview_(self.message_container)

    def _build_message_box(self):
        self.message_container = AppKit.NSView.alloc().initWithFrame_(NSMakeRect(16, 56, 148, 34))
        clear_background(self.message_container)

        self.message_box = AppKit.NSBox.alloc().initWithFrame_(NSMakeRect(0, 0, 148, 34))
        self.message_box.setBoxType_(AppKit.NSBoxCustom)
        self.message_box.setBorderType_(AppKit.NSNoBorder)
        self.message_box.setTitlePosition_(AppKit.NSNoTitle)
        self.message_box.setCornerRadius_(10)
        self.message_box.setFillColor_(AppKit.NSColor.whiteColor())
        self.message_box.setBorderColor_(AppKit.NSColor.clearColor())
        self.message_box.setTransparent_(False)
        self.message_container.addSubview_(self.message_box)

        self.message_label = AppKit.NSTextField.alloc().initWithFrame_(NSMakeRect(10, 9, 128, 16))
        self.message_label.setBezeled_(False)
        self.message_label.setEditable_(False)
        self.message_label.setSelectable_(False)
        self.message_label.setDrawsBackground_(False)
        self.message_label.setTextColor_(AppKit.NSColor.blackColor())
        self.message_label.setAlignment_(AppKit.NSTextAlignmentCenter)
        self.message_label.setFont_(AppKit.NSFont.boldSystemFontOfSize_(11))
        self.message_container.addSubview_(self.message_label)

        self._set_message_visible(False)

    def _set_message_visible(self, visible: bool):
        self.message_container.setHidden_(not visible)

    def _handle_mouse_down(self, event):
        self.window.performWindowDragWithEvent_(event)

    def _setup_socket(self):
        if self.demo_mode and not self.socket_path:
            self.sock = None
            return
        if not self.socket_path:
            self.sock = None
            return
        if os.path.exists(self.socket_path):
            try:
                os.unlink(self.socket_path)
            except OSError:
                pass
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.bind(self.socket_path)
        self.sock.listen(1)
        self.sock.setblocking(False)

    def _state_asset_name(self, state: str) -> str:
        return STATE_TO_ASSET.get(state, STATE_TO_ASSET["idle"])

    def _state_sequence(self, state: str):
        return STATE_TO_SEQUENCE.get(state, STATE_TO_SEQUENCE["idle"])

    def _strip_image(self, asset_name: str):
        key = (self.row_slug, asset_name)
        if key in self._strip_cache:
            return self._strip_cache[key]
        path = resolve_asset_path(self.row_slug, asset_name)
        image = AppKit.NSImage.alloc().initWithContentsOfFile_(str(path))
        if image is None:
            raise RuntimeError(f"Could not load image: {path}")
        self._strip_cache[key] = image
        return image

    def _sprite_frames(self, asset_name: str):
        from Quartz import CGImageCreateWithImageInRect

        key = (self.row_slug, asset_name)
        if key in self._frames_cache:
            return self._frames_cache[key]

        strip = self._strip_image(asset_name)
        cg_image = cgimage_from_nsimage(strip)
        frames = []
        for idx in range(FRAME_COUNT):
            rect = ((idx * CELL_SIZE, 0), (CELL_SIZE, CELL_SIZE))
            sub = CGImageCreateWithImageInRect(cg_image, rect)
            image = AppKit.NSImage.alloc().initWithCGImage_size_(
                sub, AppKit.NSMakeSize(CELL_SIZE * DISPLAY_SCALE, CELL_SIZE * DISPLAY_SCALE)
            )
            frames.append(image)
        self._frames_cache[key] = frames
        return frames

    def _show_current_frame(self):
        seq = self._state_sequence(self.state)
        asset_name = self._state_asset_name(self.state)
        frames = self._sprite_frames(asset_name)
        image = frames[seq[self.frame_index % len(seq)]]
        self.image_view.setImage_(image)

    def _update_message(self):
        if self.state_text:
            self.message_label.setStringValue_(self.state_text)
            self._set_message_visible(True)
        else:
            self._set_message_visible(False)

    def _apply_state(self, state: str, text: str = ""):
        self.state = state
        self.idle_time = 0.0
        self.is_sleeping = state == "sleeping"
        default_text = {
            "working": "Working…",
            "thinking": "…",
            "celebrating": "Done!",
            "sleeping": "",
            "error": "Oops!",
        }.get(state, "")
        self.state_text = text or default_text
        self.frame_index = 0
        self.frame_clock = 0.0
        self._update_message()
        self._show_current_frame()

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
                self.stop()

    def tick(self):
        self._poll_socket()
        self.idle_time += FRAME_MS / 1000.0
        if self.state == "idle" and self.idle_time > IDLE_TIMEOUT and not self.is_sleeping:
            self._apply_state("sleeping", "")

        delay = FRAME_DELAYS.get(self.state, 0.2)
        self.frame_clock += FRAME_MS / 1000.0
        if self.frame_clock >= delay:
            self.frame_clock = 0.0
            seq = self._state_sequence(self.state)
            self.frame_index = (self.frame_index + 1) % max(1, len(seq))
            self._show_current_frame()

    def stop(self):
        try:
            if getattr(self, "timer", None) is not None:
                self.timer.invalidate()
        except Exception:
            pass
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
            self.window.orderOut_(None)
        except Exception:
            pass
        self.app.stop_(None)

    def run(self):
        self.window.orderFrontRegardless()
        target = TimerTarget.alloc().initWithCallback_(self.tick)
        self._timer_target = target
        self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            FRAME_MS / 1000.0,
            target,
            "fire:",
            None,
            True,
        )
        self.app.activateIgnoringOtherApps_(False)
        self.app.run()


def main():
    parser = argparse.ArgumentParser(description="Hermes native creature sprite")
    parser.add_argument("--socket", required=False, help="Unix socket path")
    parser.add_argument("--demo", action="store_true", help="Show a visible demo bubble without socket IPC")
    parser.add_argument("--color", default=None, help="Body color hex (unused in native renderer)")
    parser.add_argument("--row", default=None, help="Sprite-sheet row slug to use")
    args = parser.parse_args()

    if not args.socket and not args.demo:
        parser.error("--socket is required unless --demo is used")

    overlay = NativeSpriteOverlay(
        socket_path=args.socket or "/tmp/slime-watchers-demo.sock",
        row_slug=args.row,
        color=args.color,
        demo_mode=args.demo,
    )
    if args.demo:
        overlay._apply_state("working", "gpt-5.4")
    overlay.run()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"native_sprite_process failed: {exc}", file=sys.stderr)
        raise
