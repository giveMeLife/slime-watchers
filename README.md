# 🟩 Slime Watchers plugin for Hermes Agent

Slime Watchers is a desktop slime companion for Hermes on macOS. It spawns a small pixel-art slime that reacts to session activity with native AppKit transparency.

| What Hermes does | Slime Watchers does |
|------------------|---------------------|
| Session starts | Appears with a random slime skin |
| Thinking (LLM call) | Shows a calm idle pose and a short status label |
| Working (tool/API call) | Walks/animates and shows the tool/model label in a white message box |
| Finishes a task | Switches to the fast celebration animation |
| Idle for 45+ seconds | Switches to a fixed sleeping pose from the sprite pack |
| Session ends | Shuts down cleanly |

## Installation

```bash
# Copy to Hermes plugins directory
cp -r ~/Desktop/hermes_plugins/slime-watchers ~/.hermes/plugins/

# Enable the plugin
hermes plugins enable slime-watchers

# Recommended runtime for the native overlay
~/.hermes/hermes-agent/venv/bin/python3 -m pip install pyobjc-core pyobjc-framework-Cocoa pillow

# Start a new Hermes session
hermes
```

## Features

- Native macOS overlay using AppKit/PyObjC
- Real transparent window with no window chrome
- Three CraftPix slime variants: Slime1, Slime2, Slime3
- Random slime per session
- Draggable overlay
- White rounded message box under the slime
- `--demo` mode for manual visual testing without socket messages
- Sleeping uses a fixed non-idle sprite pose instead of open-eyed idle
- Preview generator for sprite states: `python3 preview_sheet_states.py`

## Runtime notes

The production overlay runs through `native_sprite_process.py` and receives state updates through a Unix socket.

Useful manual test:

```bash
cd ~/.hermes/plugins/slime-watchers
~/.hermes/hermes-agent/venv/bin/python3 native_sprite_process.py --demo --row slime1
```

That launches the slime with a visible message box immediately, so you can verify placement without sending socket commands.

## Sprite attribution and credits

This plugin uses third-party sprite assets from CraftPix:

- Pack: CraftPix — Free Slime Mobs Pixel Art Top Down Sprite Pack
- Source site: https://craftpix.net/
- License reference included with the download: `License.txt` → https://craftpix.net/file-licenses/

When redistributing this plugin, previews, screenshots, recordings, or derivative packages that include these sprites, keep visible attribution to CraftPix and respect the CraftPix license terms.

Suggested credit line:

```text
Sprites: CraftPix — Free Slime Mobs Pixel Art Top Down Sprite Pack (https://craftpix.net/)
```

## File structure

```text
slime-watchers/
├── plugin.yaml
├── __init__.py
├── native_sprite_process.py
├── sprite_process.py
├── sprite_sheet.py
├── sheet_creature.py
├── preview_sheet_states.py
├── tests/
└── README.md
```

## Requirements

- macOS
- `~/.hermes/hermes-agent/venv/bin/python3` recommended
- PyObjC (`pyobjc-core`, `pyobjc-framework-Cocoa`)
- Pillow for previews/debug helpers
