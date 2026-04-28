#!/usr/bin/env python3
"""Quick visual test for the creature overlay.

Run this manually to verify:
  - Sprite appears (slime1 by default)
  - Bubble text shows
  - Window is draggable
  - Right-click menu works
  - No Python icon in Dock (if pyobjc is available)
"""

import os
import socket
import subprocess
import sys
import time

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
SOCK = "/tmp/creature-test-overlay.sock"

def main():
    if os.path.exists(SOCK):
        os.unlink(SOCK)

    # Use the same Python the plugin will use (Hermes venv is best)
    hermes_venv = os.path.expanduser("~/.hermes/hermes-agent/venv/bin/python3")
    if os.path.isfile(hermes_venv):
        py = hermes_venv
    else:
        py = sys.executable

    print(f"Launching overlay with {py} ...")
    proc = subprocess.Popen(
        [py, os.path.join(PLUGIN_DIR, "sprite_process.py"), "--socket", SOCK, "--row", "slime1"],
        stdout=sys.stdout,
        stderr=sys.stderr,
    )

    time.sleep(2)

    # Send a "working" state so the bubble shows text
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCK)
        s.sendall(b'{"cmd":"state","state":"working","text":"Hello!"}\n')
        time.sleep(0.2)
        s.close()
    except Exception as e:
        print("Socket send failed:", e)

    print("Overlay should be visible now. Press Ctrl+C to quit.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.connect(SOCK)
            s.sendall(b'{"cmd":"quit"}\n')
            s.close()
        except Exception:
            pass
        proc.wait(timeout=5)
        print("Bye!")

if __name__ == "__main__":
    main()
