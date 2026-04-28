import importlib.util
import inspect
import unittest
from pathlib import Path
from unittest.mock import patch


class SpriteProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plugin_path = Path(__file__).resolve().parents[1] / "sprite_process.py"
        spec = importlib.util.spec_from_file_location("slime_watchers_process", plugin_path)
        cls.module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(cls.module)

    def test_no_legacy_renderer_import_in_source(self):
        source = inspect.getsource(self.module)
        self.assertNotIn("from creature import Creature", source)
        self.assertNotIn("legacy tkinter-drawn slime", source.lower())
        self.assertNotIn("Creature()", source)

    def test_setup_renderer_is_sheet_only(self):
        source = inspect.getsource(self.module.SpriteWindow._setup_renderer)
        self.assertIn("SheetCreature", source)
        self.assertNotIn("legacy", source.lower())
        self.assertNotIn("except Exception", source)

    def test_renderer_uses_sheet_slug_argument(self):
        source = inspect.getsource(self.module.main)
        self.assertIn("--row", source)
        self.assertIn("row_slug=args.row", source)

    def test_window_requests_transparent_native_mode(self):
        source = inspect.getsource(self.module.SpriteWindow._setup_window)
        self.assertIn('attributes("-transparent"', source)
        self.assertIn('attributes("-alpha", 1.0)', source)

    def test_native_overlay_proof_script_exists(self):
        proof = Path(__file__).resolve().parents[1] / "native_overlay_proof.py"
        self.assertTrue(proof.exists())

    def test_native_overlay_proof_uses_appkit_and_layered_window(self):
        proof = Path(__file__).resolve().parents[1] / "native_overlay_proof.py"
        source = proof.read_text()
        self.assertIn("import AppKit", source)
        self.assertIn("import objc", source)
        self.assertIn("NSWindow", source)
        self.assertIn("setOpaque_(False)", source)
        self.assertIn("NSColor.clearColor", source)
        self.assertIn("NSImageView", source)
        self.assertIn("orderFrontRegardless", source)
        self.assertIn("AUTO_CLOSE_SECONDS", source)
        self.assertIn("self.app.stop_", source)
        self.assertNotIn("tkinter", source)

    def test_native_overlay_proof_mentions_transparent_png_source(self):
        proof = Path(__file__).resolve().parents[1] / "native_overlay_proof.py"
        source = proof.read_text()
        self.assertIn("Without_shadow", source)
        self.assertIn("slime1", source.lower())

    def test_native_sprite_process_script_exists(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        self.assertTrue(native.exists())

    def test_native_sprite_process_uses_appkit_and_socket(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("import AppKit", source)
        self.assertIn("import socket", source)
        self.assertIn("import select", source)
        self.assertIn("NSWindow", source)
        self.assertIn("NSImageView", source)
        self.assertIn("WINDOW_H = 240", source)
        self.assertIn("def _poll_socket", source)
        self.assertIn('if cmd == "state":', source)
        self.assertIn('elif cmd == "quit":', source)
        self.assertIn("performWindowDragWithEvent_", source)
        self.assertIn("screen.visibleFrame()", source)
        self.assertNotIn("tkinter", source)

    def test_native_sprite_process_supports_demo_flag(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn('parser.add_argument("--demo", action="store_true", help="Show a visible demo bubble without socket IPC")', source)
        self.assertIn('if not args.socket and not args.demo:', source)
        self.assertIn('parser.error("--socket is required unless --demo is used")', source)
        self.assertIn('socket_path=args.socket or "/tmp/slime-watchers-demo.sock"', source)

    def test_native_sprite_process_demo_applies_visible_state_before_run(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn('if args.demo:', source)
        self.assertIn('overlay._apply_state("working", "gpt-5.4")', source)
        self.assertIn('overlay.run()', source)

    def test_native_sprite_process_has_faster_working_animation(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn('"working": 0.08', source)
        self.assertIn('"celebrating": 0.10', source)
        self.assertIn('"thinking": 0.14', source)

    def test_native_sprite_process_positions_overlay_in_bottom_band(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("DEFAULT_BOTTOM_MARGIN = 28", source)
        self.assertIn("DEFAULT_SIDE_MARGIN = 30", source)
        self.assertIn("screen.visibleFrame()", source)
        self.assertIn("frame.origin.y + DEFAULT_BOTTOM_MARGIN", source)
        self.assertIn("frame.origin.x + frame.size.width - WINDOW_W - DEFAULT_SIDE_MARGIN", source)

    def test_native_sprite_process_supports_dragging(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("TrackingView", source)
        self.assertIn("mouseDown_", source)
        self.assertIn("performWindowDragWithEvent_", source)
        self.assertIn("setMovableByWindowBackground_(True)", source)

    def test_native_sprite_process_uses_bottom_message_box(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("self.message_container = AppKit.NSView.alloc().initWithFrame_(NSMakeRect(16, 56, 148, 34))", source)
        self.assertIn("self.message_box = AppKit.NSBox.alloc().initWithFrame_(NSMakeRect(0, 0, 148, 34))", source)
        self.assertIn("self.message_label = AppKit.NSTextField.alloc().initWithFrame_(NSMakeRect(10, 9, 128, 16))", source)
        self.assertIn("self.message_box.setCornerRadius_(10)", source)
        self.assertIn("boldSystemFontOfSize_(11)", source)

    def test_native_sprite_process_removes_cloud_and_thought_mode(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertNotIn("bubble_container", source)
        self.assertNotIn("bubble_puffs", source)
        self.assertNotIn("thought_tail_parts", source)
        self.assertNotIn("_set_bubble_mode", source)
        self.assertNotIn("NSCircle", source)

    def test_native_sprite_process_message_box_is_below_slime(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("self.image_view = AppKit.NSImageView.alloc().initWithFrame_(NSMakeRect(26, 44, 128, 128))", source)
        self.assertIn("self.view.addSubview_(self.image_view)", source)
        self.assertIn("self.view.addSubview_(self.message_container)", source)

    def test_native_sprite_process_message_box_updates_text(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("self.message_label.setStringValue_", source)
        self.assertIn("self._set_message_visible(True)", source)
        self.assertIn("self._set_message_visible(False)", source)

    def test_native_sprite_process_sleeping_uses_alt_asset_and_single_frame(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        sheet = (Path(__file__).resolve().parents[1] / "sprite_sheet.py").read_text()
        self.assertIn('"sleeping": "Death"', sheet)
        self.assertIn('"sleeping": [1]', sheet)
        self.assertIn('"sleeping": ""', source)

    def test_native_sprite_process_image_is_raised_to_leave_room_for_message_box(self):
        native = Path(__file__).resolve().parents[1] / "native_sprite_process.py"
        source = native.read_text()
        self.assertIn("NSMakeRect(26, 44, 128, 128)", source)

    def test_plugin_uses_native_process_name(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn('sprite_script = plugin_dir / "native_sprite_process.py"', source)
        self.assertNotIn('sprite_script = plugin_dir / "sprite_process.py"', source)

    def test_plugin_prefers_native_overlay_python_probe(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn('import AppKit; print(\'ok\')', source)
        self.assertNotIn('import Cocoa; print(\'ok\')', source)
        self.assertNotIn('import tkinter; r=tkinter.Tk(); r.withdraw(); r.destroy();', source)

    def test_plugin_still_sends_socket_state_messages(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn('json.dumps({"cmd": "state", "state": state, "text": text})', source)
        self.assertIn('b\'{"cmd": "quit"}\\n\'', source)

    def test_plugin_uses_random_row_choice_not_model_hash(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn("def _random_row_slug", source)
        self.assertIn("random.choice(ROW_SLUGS)", source)
        self.assertNotIn("_row_slug_for_model(model, session_id)", source)
        self.assertNotIn("_stable_row_slug", source)
        self.assertNotIn("hashlib", source)

    def test_plugin_sets_random_row_on_session_start(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn("_session_row_slug = _random_row_slug()", source)
        self.assertNotIn("_session_row_slug = _row_slug_for_model(model, session_id)", source)

    def test_plugin_keeps_model_tracking_even_with_random_slime(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn("_session_model = model", source)
        self.assertIn("_session_id = session_id", source)

    def test_plugin_still_sends_explicit_row_to_native_process(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn('cmd.extend(["--row", _session_row_slug])', source)
        self.assertIn('if _session_row_slug:', source)

    def test_plugin_random_slime_color_is_still_independent(self):
        plugin = Path(__file__).resolve().parents[1] / "__init__.py"
        source = plugin.read_text()
        self.assertIn("def _random_slime_color", source)
        self.assertIn("session_color = _random_slime_color()", source)

    def test_row_slug_is_passed_into_sheet_creature(self):
        created = {}

        class DummySheetCreature:
            def __init__(self, canvas, cx, cy, body_color=None, row_slug=None):
                created["row_slug"] = row_slug
                self.row_slug = row_slug

        dummy = object.__new__(self.module.SpriteWindow)
        dummy.canvas = object()
        dummy.color = "#123456"
        dummy.row_slug = "slime_verde"

        with patch.object(self.module, "SheetCreature", DummySheetCreature):
            self.module.SpriteWindow._setup_renderer(dummy)

        self.assertEqual(created["row_slug"], "slime_verde")
        self.assertEqual(dummy.row_slug, "slime_verde")

    def test_setup_renderer_uses_sheet_creature_only(self):
        created = {}

        class DummySheetCreature:
            def __init__(self, canvas, cx, cy, body_color=None, row_slug=None):
                created["args"] = (canvas, cx, cy, body_color, row_slug)
                self.row_slug = row_slug

        dummy = object.__new__(self.module.SpriteWindow)
        dummy.canvas = object()
        dummy.color = "#123456"
        dummy.row_slug = "slime_verde"

        with patch.object(self.module, "SheetCreature", DummySheetCreature):
            self.module.SpriteWindow._setup_renderer(dummy)

        self.assertEqual(created["args"][4], "slime_verde")
        self.assertEqual(dummy.creature.row_slug, "slime_verde")

    def test_setup_renderer_raises_clear_error_when_sheet_renderer_unavailable(self):
        dummy = object.__new__(self.module.SpriteWindow)
        dummy.canvas = object()
        dummy.color = None
        dummy.row_slug = None

        class BrokenSheetCreature:
            def __init__(self, *args, **kwargs):
                raise RuntimeError("sheet unavailable")

        with patch.object(self.module, "SheetCreature", BrokenSheetCreature):
            with self.assertRaises(RuntimeError):
                self.module.SpriteWindow._setup_renderer(dummy)


if __name__ == "__main__":
    unittest.main()
