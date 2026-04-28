#!/usr/bin/env python3
from pathlib import Path

import AppKit

from native_sprite_process import NativeSpriteOverlay

OUT_DIR = Path("/tmp/creature-debug")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def save_view_png(view, path: Path):
    bounds = view.bounds()
    width = int(bounds.size.width)
    height = int(bounds.size.height)
    rep = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bitmapFormat_bytesPerRow_bitsPerPixel_(
        None,
        width,
        height,
        8,
        4,
        True,
        False,
        AppKit.NSCalibratedRGBColorSpace,
        0,
        0,
        0,
    )
    view.cacheDisplayInRect_toBitmapImageRep_(bounds, rep)
    data = rep.representationUsingType_properties_(AppKit.NSPNGFileType, None)
    data.writeToFile_atomically_(str(path), True)


def main():
    app = AppKit.NSApplication.sharedApplication()
    app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyAccessory)

    overlay = NativeSpriteOverlay(socket_path=None, row_slug="slime1", color=None, demo_mode=True)
    overlay._apply_state("working", "gpt-5.4")
    overlay.window.display()
    overlay.view.display()
    overlay.message_container.display()

    save_view_png(overlay.message_container, OUT_DIR / "message_box_only.png")
    save_view_png(overlay.view, OUT_DIR / "overlay_full.png")
    print(str(OUT_DIR / "message_box_only.png"))
    print(str(OUT_DIR / "overlay_full.png"))


if __name__ == "__main__":
    main()
