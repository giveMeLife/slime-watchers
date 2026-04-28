#!/usr/bin/env python3
"""Debug visual test: oversized sprite with red border for visibility."""

import os
import socket
import subprocess
import sys
import time

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
SOCK = "/tmp/creature-debug.sock"

def main():
    if os.path.exists(SOCK):
        os.unlink(SOCK)

    hermes_venv = os.path.expanduser("~/.hermes/hermes-agent/venv/bin/python3")
    py = hermes_venv if os.path.isfile(hermes_venv) else sys.executable

    print("Launching DEBUG overlay...")
    env = os.environ.copy()
    env["CREATURE_DEBUG"] = "1"
    proc = subprocess.Popen(
        [py, os.path.join(PLUGIN_DIR, "sprite_process.py"), "--socket", SOCK, "--row", "slime1"],
        stdout=sys.stdout,
        stderr=sys.stderr,
        env=env,
    )

    time.sleep(2)

    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(SOCK)
        s.sendall(b'{"cmd":"state","state":"working","text":"Hello!"}\n')
        time.sleep(0.2)
        s.close()
    except Exception as e:
        print("Socket send failed:", e)

    print("DEBUG overlay should be visible with BIG sprite + RED border. Press Ctrl+C to quit.")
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
