#!/usr/bin/env python3
"""Compare 4 methods of showing a transparent PNG in a Tk macOS overlay.

Run: python3 test_transparency_methods.py

After 8 seconds it closes automatically. Tell me which methods show the sprite.
"""

import os
import sys
import time
import tkinter as tk

# Path to a known slime frame
PNG_PATH = os.path.expanduser(
    "~/Downloads/craftpix-net-788364-free-slime-mobs-pixel-art-top-down-sprite-pack/"
    "PNG/Slime1/Without_shadow/Slime1_Idle_without_shadow.png"
)

if not os.path.exists(PNG_PATH):
    print("Sprite not found at:", PNG_PATH)
    sys.exit(1)

root = tk.Tk()
root.title("Transparency Test")
root.overrideredirect(True)
root.attributes("-topmost", True)
root.attributes("-transparent", True)
root.attributes("-alpha", 1.0)
root.configure(bg="systemTransparent")
root.geometry("500x300+200+200")

# Load the full strip and crop first frame
strip = tk.PhotoImage(file=PNG_PATH, master=root)
frame = tk.PhotoImage(master=root, width=64, height=64)
frame.tk.call(str(frame), "copy", str(strip), "-from", 0, 0, 64, 64)

# Method 1: Label with NO bg attribute at all
l1 = tk.Label(root, image=frame, bd=0, highlightthickness=0, borderwidth=0, relief="flat")
l1.image = frame
l1.place(x=20, y=100, width=64, height=64)
tk.Label(root, text="M1: no bg", bg="white").place(x=20, y=170)

# Method 2: Label with bg="systemTransparent"
l2 = tk.Label(root, image=frame, bd=0, highlightthickness=0, borderwidth=0, relief="flat", bg="systemTransparent")
l2.image = frame
l2.place(x=140, y=100, width=64, height=64)
tk.Label(root, text="M2: systemTransparent", bg="white").place(x=100, y=170)

# Method 3: Canvas with create_image
c3 = tk.Canvas(root, width=64, height=64, highlightthickness=0, bd=0, bg="systemTransparent")
c3.place(x=280, y=100)
c3.create_image(32, 32, image=frame, anchor="center")
c3.image = frame
tk.Label(root, text="M3: canvas img", bg="white").place(x=260, y=170)

# Method 4: Label inside Canvas via create_window
l4 = tk.Label(root, image=frame, bd=0, highlightthickness=0, borderwidth=0, relief="flat", bg="systemTransparent")
l4.image = frame
c4 = tk.Canvas(root, width=64, height=64, highlightthickness=0, bd=0, bg="systemTransparent")
c4.place(x=400, y=100)
c4.create_window(32, 32, window=l4, anchor="center")
c4.image = frame
tk.Label(root, text="M4: canvas+label", bg="white").place(x=380, y=170)

root.after(8000, root.destroy)
root.mainloop()
