"""Slime Watchers plugin for Hermes Agent.

Spawns a native macOS pixel-art slime overlay that reacts to Hermes session
state:
  - Idle:     calm idle pose
  - Working:  animated movement + compact message box under the slime
  - Thinking: short status text in the same message box
  - Done:     faster celebration animation + completion label
  - Sleeping: fixed non-idle sleep pose from the sprite pack after 45s idle

The plugin uses the CraftPix slime sprite pack through a native AppKit overlay.

Installation:
    1. Copy/symlink this directory to ~/.hermes/plugins/slime-watchers/
    2. Run: hermes plugins enable slime-watchers
    3. Start a new Hermes session — the slime appears automatically!

Window behavior:
  - Always on top
  - Draggable (click and drag)
  - Native transparent window on macOS
  - Auto-sleeps after 45 seconds of inactivity
  - Cleans up when the session ends
"""

from __future__ import annotations

import json
import logging
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# ── Module state ────────────────────────────────────────────────────────────

_sprite_process: Optional[subprocess.Popen] = None
_socket_path: Optional[str] = None
_socket_conn: Optional[socket.socket] = None
_last_state: str = "idle"
_session_id: Optional[str] = None
_session_model: Optional[str] = None
_session_row_slug: Optional[str] = None

# Idle timer: how long since last activity (for auto-sleep)
_last_activity_time: float = 0.0


def _random_row_slug() -> str:
    """Pick a random slime row for each newly spawned terminal/session."""
    import random
    from sprite_sheet import ROW_SLUGS

    return random.choice(ROW_SLUGS)


def _random_slime_color() -> str:
    """Backward-compatible color used when no sheet skin is available."""
    import random
    colors = [
        "#7EC8E3", "#95E1D3", "#F38181", "#AA96DA", "#FCE38A",
        "#A8E6CF", "#FFB7B2", "#B5EAD7", "#C7CEEA", "#FF9AA2",
        "#70C1B3", "#F67280", "#355C7D", "#E2F0CB", "#FFD1DC",
    ]
    return random.choice(colors)


def _find_python_with_tk() -> Optional[str]:
    """Find a Python executable with AppKit/PyObjC for the native overlay."""
    hermes_venv = Path.home() / ".hermes" / "hermes-agent" / "venv" / "bin" / "python3"
    candidates = [
        str(hermes_venv),
        "/opt/homebrew/bin/python3.14",
        "/opt/homebrew/bin/python3.13",
        "/opt/homebrew/bin/python3.12",
        "/usr/bin/python3",
    ]

    if sys.executable not in candidates:
        candidates.append(sys.executable)
    else:
        candidates = [c for c in candidates if c != sys.executable] + [sys.executable]

    seen = set()
    candidates = [c for c in candidates if not (c in seen or seen.add(c))]

    test_script = "import AppKit; print('ok')"

    for exe in candidates:
        if not exe or not os.path.isfile(exe):
            continue
        try:
            result = subprocess.run([exe, "-c", test_script], capture_output=True, timeout=5)
            if result.returncode == 0 and b"ok" in result.stdout:
                logger.debug("slime-watchers: using native overlay Python from %s", exe)
                return exe
        except Exception:
            continue

    return None


# ── Plugin entry point ──────────────────────────────────────────────────────

def register(ctx):
    """Plugin entry point — called by Hermes plugin loader."""
    ctx.register_hook("on_session_start", _on_session_start)
    ctx.register_hook("on_session_end", _on_session_end)
    ctx.register_hook("on_session_finalize", _on_session_finalize)
    ctx.register_hook("pre_api_request", _pre_api_request)
    ctx.register_hook("post_api_request", _post_api_request)
    ctx.register_hook("pre_tool_call", _pre_tool_call)
    ctx.register_hook("post_tool_call", _post_tool_call)
    ctx.register_hook("pre_llm_call", _pre_llm_call)
    ctx.register_hook("post_llm_call", _post_llm_call)

    logger.info("slime-watchers: plugin registered, hooks attached")


# ── Sprite process management ───────────────────────────────────────────────

def _spawn_sprite():
    """Spawn the sprite overlay process if not already running."""
    global _sprite_process, _socket_path, _socket_conn

    if _sprite_process and _sprite_process.poll() is None:
        return

    plugin_dir = Path(__file__).parent
    sprite_script = plugin_dir / "native_sprite_process.py"
    if not sprite_script.exists():
        logger.error("slime-watchers: native_sprite_process.py not found at %s", sprite_script)
        return

    pid = os.getpid()
    _socket_path = f"/tmp/slime-watchers-{pid}.sock"

    if os.path.exists(_socket_path):
        try:
            os.unlink(_socket_path)
        except OSError:
            pass

    python_exe = _find_python_with_tk()
    if not python_exe:
        logger.error("slime-watchers: no Python with AppKit found")
        return

    session_color = _random_slime_color()

    try:
        cmd = [python_exe, str(sprite_script), "--socket", _socket_path]
        if session_color:
            cmd.extend(["--color", session_color])
        if _session_row_slug:
            cmd.extend(["--row", _session_row_slug])

        _sprite_process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        logger.info("slime-watchers: spawned sprite (pid=%d, color=%s, row=%s)",
                     _sprite_process.pid, session_color, _session_row_slug)
        time.sleep(0.5)
        _connect_socket()
    except Exception as e:
        logger.error("slime-watchers: failed to spawn sprite: %s", e)
        _sprite_process = None


def _connect_socket():
    """Connect to the sprite process's Unix domain socket."""
    global _socket_conn

    if not _socket_path or not os.path.exists(_socket_path):
        return

    for attempt in range(5):
        try:
            _socket_conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            _socket_conn.connect(_socket_path)
            _socket_conn.setblocking(False)
            logger.debug("slime-watchers: connected to sprite socket")
            return
        except (ConnectionRefusedError, FileNotFoundError, OSError):
            time.sleep(0.2)
            continue

    logger.warning("slime-watchers: could not connect to sprite socket after 5 attempts")
    _socket_conn = None


def _send_state(state: str, text: str = ""):
    """Send a state command to the sprite process via socket."""
    global _socket_conn, _last_state, _last_activity_time

    _last_state = state
    _last_activity_time = time.time()

    if not _socket_conn:
        _connect_socket()
        if not _socket_conn:
            return

    msg = json.dumps({"cmd": "state", "state": state, "text": text}) + "\n"
    try:
        _socket_conn.sendall(msg.encode("utf-8"))
    except (BrokenPipeError, ConnectionResetError, OSError):
        _socket_conn = None
        _connect_socket()
        if _socket_conn:
            try:
                _socket_conn.sendall(msg.encode("utf-8"))
            except Exception:
                pass


def _kill_sprite():
    """Shut down the sprite process and clean up."""
    global _sprite_process, _socket_conn, _socket_path

    if _socket_conn:
        try:
            _socket_conn.sendall(b'{"cmd": "quit"}\n')
        except Exception:
            pass
        try:
            _socket_conn.close()
        except Exception:
            pass
        _socket_conn = None

    if _sprite_process:
        try:
            _sprite_process.terminate()
            _sprite_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            _sprite_process.kill()
        except Exception:
            pass
        _sprite_process = None

    if _socket_path and os.path.exists(_socket_path):
        try:
            os.unlink(_socket_path)
        except OSError:
            pass
        _socket_path = None


# ── Hook handlers ───────────────────────────────────────────────────────────

def _on_session_start(session_id: str = "", model: str = "", platform: str = "", **kw):
    """Spawn the creature when a new session starts."""
    global _session_id, _session_model, _session_row_slug
    _session_id = session_id
    _session_model = model
    _session_row_slug = _random_row_slug()
    logger.info("slime-watchers: session started (id=%s, model=%s, row=%s)", session_id, model, _session_row_slug)
    _spawn_sprite()


def _on_session_end(session_id: str = "", completed: bool = False,
                    interrupted: bool = False, **kw):
    """Called at the end of each conversation turn — DO NOT kill the sprite.

    The creature stays alive across all turns within a session. Only
    on_session_finalize (CLI exit) should kill it.
    """
    if _sprite_process and _sprite_process.poll() is None:
        _send_state("idle")


def _on_session_finalize(session_id: str = None, platform: str = "", **kw):
    """Called once when the CLI session actually exits — kill the sprite."""
    logger.info("slime-watchers: session finalized, shutting down sprite")
    if _sprite_process and _sprite_process.poll() is None:
        _send_state("celebrating", "Bye! 👋")
        import threading
        threading.Timer(2.0, _kill_sprite).start()
    else:
        _kill_sprite()


def _pre_api_request(task_id: str = "", session_id: str = "", model: str = "",
                     provider: str = "", api_call_count: int = 0, **kw):
    """Show working state when an API request starts.

    Also serves as fallback spawn point for resumed sessions where
    on_session_start doesn't fire.
    """
    if not _sprite_process or _sprite_process.poll() is not None:
        _spawn_sprite()

    label = f"{model.split('/')[-1]}" if model else "Working..."
    _send_state("working", label)


def _post_api_request(task_id: str = "", session_id: str = "", model: str = "",
                      finish_reason: str = "", assistant_tool_call_count: int = 0,
                      **kw):
    """Return to idle after API request completes."""
    if assistant_tool_call_count > 0:
        return
    _send_state("idle")


def _pre_tool_call(tool_name: str = "", args: dict = None, task_id: str = "",
                   session_id: str = "", **kw):
    """Show tool name when a tool call starts."""
    _send_state("working", tool_name or "tool")


def _post_tool_call(tool_name: str = "", args: dict = None, result: str = "",
                    task_id: str = "", session_id: str = "", **kw):
    """Brief idle flash between tool calls."""
    if result and ("error" in str(result).lower()[:100] or
                   "traceback" in str(result).lower()[:200]):
        _send_state("error", "Oops!")
    else:
        _send_state("idle")


def _pre_llm_call(session_id: str = "", user_message: str = "",
                  is_first_turn: bool = False, **kw):
    """Show thinking state when LLM is about to generate."""
    _send_state("thinking")


def _post_llm_call(session_id: str = "", assistant_response: str = "",
                   **kw):
    """Celebrate when the LLM finishes with a response."""
    if assistant_response and len(assistant_response.strip()) > 5:
        _send_state("celebrating", "Done!")
        import threading
        threading.Timer(3.0, lambda: _send_state("idle")).start()
    else:
        _send_state("idle")
