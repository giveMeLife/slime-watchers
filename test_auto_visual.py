#!/usr/bin/env python3
"""Automated visual test: spawn overlay, capture screen, save screenshot."""

import os
import socket
import subprocess
import sys
import time

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
SOCK = "/tmp/creature-auto-test.sock"
SCREENSHOT = "/tmp/creature-screenshot.png"

def main():
    if os.path.exists(SOCK):
        os.unlink(SOCK)

    hermes_venv = os.path.expanduser("~/.hermes/hermes-agent/venv/bin/python3")
    py = hermes_venv if os.path.isfile(hermes_venv) else sys.executable

    print("Launching overlay...")
    proc = subprocess.Popen(
        [py, os.path.join(PLUGIN_DIR, "sprite_process.py"), "--socket", SOCK, "--row", "slime1"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    time.sleep(2)

    # Send working state to show bubble + sprite
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCK)
        s.sendall(b'{"cmd":"state","state":"working","text":"Hello!"}\n')
        s.close()
    except Exception as e:
        print("Socket warning:", e)

    time.sleep(1)

    # Capture screen
    print("Capturing screenshot...")
    subprocess.run(["screencapture", "-x", SCREENSHOT], check=False)

    # Quit overlay
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCK)
        s.sendall(b'{"cmd":"quit"}\n')
        s.close()
    except Exception:
        pass

    proc.wait(timeout=5)
    print(f"Screenshot saved to: {SCREENSHOT}")

if __name__ == "__main__":
    main()
