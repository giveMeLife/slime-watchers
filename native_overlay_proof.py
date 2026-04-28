#!/usr/bin/env python3
"""Prueba mínima de overlay nativo macOS con AppKit.

Objetivo: mostrar un PNG transparente del slime en una ventana realmente
transparente, sin usar Tk para la composición visual.

Run:
  ~/.hermes/hermes-agent/venv/bin/python3 native_overlay_proof.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import AppKit
import objc
from Foundation import NSMakeRect, NSObject, NSTimer

from sprite_sheet import DEFAULT_SOURCE_DIR

WINDOW_W = 180
WINDOW_H = 180
DEFAULT_MARGIN = 30
FRAME_MS = 140
AUTO_CLOSE_SECONDS = 12
SLIME_PATH = DEFAULT_SOURCE_DIR / "Slime1" / "Without_shadow" / "Slime1_Idle_without_shadow.png"
FRAME_COUNT = 6
CELL_SIZE = 64
DISPLAY_SCALE = 2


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


def sprite_frames_from_strip(strip_image):
    from Quartz import CGImageCreateWithImageInRect

    frames = []
    cg_image = cgimage_from_nsimage(strip_image)
    for idx in range(FRAME_COUNT):
        rect = ((idx * CELL_SIZE, 0), (CELL_SIZE, CELL_SIZE))
        sub = CGImageCreateWithImageInRect(cg_image, rect)
        image = AppKit.NSImage.alloc().initWithCGImage_size_(
            sub, AppKit.NSMakeSize(CELL_SIZE * DISPLAY_SCALE, CELL_SIZE * DISPLAY_SCALE)
        )
        frames.append(image)
    return frames


class NativeOverlayProof:
    def __init__(self):
        if not SLIME_PATH.exists():
            raise FileNotFoundError(f"Sprite not found: {SLIME_PATH}")

        self.app = AppKit.NSApplication.sharedApplication()
        self.app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)

        screen = AppKit.NSScreen.mainScreen()
        frame = screen.frame()
        x = frame.size.width - WINDOW_W - DEFAULT_MARGIN
        y = frame.size.height - WINDOW_H - DEFAULT_MARGIN - 80

        self.window = AppKit.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, WINDOW_W, WINDOW_H),
            AppKit.NSWindowStyleMaskBorderless,
            AppKit.NSBackingStoreBuffered,
            False,
        )
        self.window.setOpaque_(False)
        self.window.setBackgroundColor_(AppKit.NSColor.clearColor())
        self.window.setHasShadow_(False)
        self.window.setLevel_(AppKit.NSStatusWindowLevel)
        self.window.setIgnoresMouseEvents_(False)
        self.window.setCollectionBehavior_(
            AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
            | AppKit.NSWindowCollectionBehaviorStationary
            | AppKit.NSWindowCollectionBehaviorIgnoresCycle
        )

        self.view = AppKit.NSView.alloc().initWithFrame_(NSMakeRect(0, 0, WINDOW_W, WINDOW_H))
        clear_background(self.view)
        self.window.setContentView_(self.view)

        self.bubble = AppKit.NSTextField.alloc().initWithFrame_(NSMakeRect(40, 120, 100, 28))
        self.bubble.setStringValue_("runtime")
        self.bubble.setBezeled_(False)
        self.bubble.setEditable_(False)
        self.bubble.setSelectable_(False)
        self.bubble.setDrawsBackground_(True)
        self.bubble.setBackgroundColor_(AppKit.NSColor.whiteColor())
        self.bubble.setTextColor_(AppKit.NSColor.blackColor())
        self.bubble.setAlignment_(AppKit.NSTextAlignmentCenter)
        self.view.addSubview_(self.bubble)

        self.image_view = AppKit.NSImageView.alloc().initWithFrame_(NSMakeRect(26, 26, 128, 128))
        self.image_view.setImageScaling_(AppKit.NSImageScaleAxesIndependently)
        self.image_view.setImageAlignment_(AppKit.NSImageAlignCenter)
        self.view.addSubview_(self.image_view)

        self.strip = AppKit.NSImage.alloc().initWithContentsOfFile_(str(SLIME_PATH))
        if self.strip is None:
            raise RuntimeError(f"Could not load image: {SLIME_PATH}")

        self.frame_index = 0
        self.frames = sprite_frames_from_strip(self.strip)
        self._show_frame(0)

    def _show_frame(self, idx):
        self.image_view.setImage_(self.frames[idx % len(self.frames)])

    def tick(self):
        self.frame_index = (self.frame_index + 1) % len(self.frames)
        self._show_frame(self.frame_index)

    def stop(self):
        try:
            if getattr(self, "timer", None) is not None:
                self.timer.invalidate()
        except Exception:
            pass
        try:
            if getattr(self, "_stop_timer", None) is not None:
                self._stop_timer.invalidate()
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
        stop_target = TimerTarget.alloc().initWithCallback_(self.stop)
        self._timer_target = target
        self._stop_target = stop_target
        self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            FRAME_MS / 1000.0,
            target,
            "fire:",
            None,
            True,
        )
        self._stop_timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            AUTO_CLOSE_SECONDS,
            stop_target,
            "fire:",
            None,
            False,
        )
        self.app.activateIgnoringOtherApps_(False)
        self.app.run()


def main():
    proof = NativeOverlayProof()
    proof.run()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"native_overlay_proof failed: {exc}", file=sys.stderr)
        raise
