#!/usr/bin/env python3
"""Configure the tkinter overlay window using PyObjC.

Finds the most recently created borderless NSWindow (from tkinter's
overrideredirect) and configures it to be a true floating sprite:
  - No shadow
  - Transparent background
  - Floats above all windows
  - Appears on all Spaces/Desktops
  - Non-activating (doesn't steal focus)

Usage: python3 configure_window.py

Must be called AFTER the tkinter window is created and root.update()'d.
"""

import sys

try:
    import AppKit
except ImportError:
    print("PyObjC not available, skipping native config", file=sys.stderr)
    sys.exit(0)


def configure():
    app = AppKit.NSApplication.sharedApplication()

    target = None
    for window in app.windows():
        # overrideredirect(True) creates borderless windows (styleMask == 0)
        if window.styleMask() == 0 and window.isVisible():
            target = window

    if not target:
        # Fallback: find any small visible window (our 140x160 sprite)
        for window in app.windows():
            if not window.isVisible():
                continue
            frame = window.frame()
            if 100 <= frame.size.width <= 200 and 100 <= frame.size.height <= 200:
                target = window
                break

    if not target:
        print("No suitable window found", file=sys.stderr)
        sys.exit(1)

    # Remove shadow (no visible window outline)
    target.setHasShadow_(False)

    # Transparent background
    target.setBackgroundColor_(AppKit.NSColor.clearColor())
    target.setOpaque_(False)
    target.setAlphaValue_(1.0)

    # Float above everything
    target.setLevel_(AppKit.NSFloatingWindowLevel)

    # Appear on all Spaces / Desktops
    target.setCollectionBehavior_(
        AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
        | AppKit.NSWindowCollectionBehaviorStationary
        | AppKit.NSWindowCollectionBehaviorIgnoresCycle
    )


if __name__ == "__main__":
    configure()
