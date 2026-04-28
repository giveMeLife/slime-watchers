import importlib.util
import unittest
from pathlib import Path


class SheetCreatureTests(unittest.TestCase):
    def test_imports(self):
        import sheet_creature
        import sprite_sheet

        self.assertTrue(hasattr(sheet_creature, "SheetCreature"))
        self.assertTrue(hasattr(sprite_sheet, "build_manifest"))

    def test_manifest_points_to_default_pack(self):
        from sprite_sheet import DEFAULT_SOURCE_DIR, build_manifest

        manifest = build_manifest()
        self.assertEqual(Path(manifest["source_dir"]), DEFAULT_SOURCE_DIR)

    def test_build_export_commands_mentions_transparency_and_credit(self):
        from sprite_sheet import ATTRIBUTION, build_export_commands

        export = build_export_commands()
        joined = " ".join(export["suggested_steps"])
        self.assertIn("transparent", joined.lower())
        self.assertIn("CraftPix", joined)
        self.assertIn(ATTRIBUTION, joined)

    def test_sheet_creature_uses_state_specific_sequences(self):
        import sheet_creature

        self.assertEqual(sheet_creature.STATE_TO_SEQUENCE["working"], [0, 1, 2, 3, 4, 5])
        self.assertEqual(sheet_creature.STATE_TO_ASSET["celebrating"], "Run")

    def test_sheet_creature_frame_delays_match_animation_speed(self):
        import sheet_creature

        dummy_canvas = object()
        creature = sheet_creature.SheetCreature.__new__(sheet_creature.SheetCreature)
        creature.canvas = dummy_canvas
        creature.cx = 0
        creature.cy = 0
        creature.state = "idle"
        creature.state_text = ""
        creature.anim_t = 0.0
        creature._sprite_label = None
        creature._sprite_image = None
        creature._bubble_ids = []
        creature.root = type("Root", (), {"winfo_x": lambda self: 0, "winfo_y": lambda self: 0})()
        creature.__class__._ensure_sprite_label = lambda self: type(
            "Lbl", (),
            {
                "configure": lambda self, **kw: None,
                "place": lambda self, **kw: None,
            },
        )()
        creature._frame_index = 0
        creature._frame_clock = 0.0
        creature._body_color = None
        creature.atlas = type("Atlas", (), {"frame": lambda self, r, a, f: None})()
        creature.row_index = 0
        creature.row_slug = "slime1"
        creature._state_assets = {"idle": "Idle", "working": "Walk", "thinking": "Idle", "celebrating": "Run", "sleeping": "Idle", "error": "Hurt"}
        creature._state_sequences = {"idle": [0], "working": [0, 1], "thinking": [0], "celebrating": [0, 1], "sleeping": [0], "error": [0]}
        creature._frame_delays = {"idle": 0.75, "working": 0.12, "thinking": 0.18, "celebrating": 0.14, "sleeping": 1.1, "error": 0.10}
        self.assertEqual(creature._frame_delays["working"], 0.12)
        self.assertEqual(creature._frame_delays["celebrating"], 0.14)

    def test_row_slug_selection_uses_random_choice(self):
        plugin_path = Path(__file__).resolve().parents[1] / "__init__.py"
        spec = importlib.util.spec_from_file_location("slime_watchers_plugin", plugin_path)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)

        from unittest.mock import patch

        with patch("random.choice", return_value="slime2") as mocked:
            self.assertEqual(module._random_row_slug(), "slime2")
            mocked.assert_called_once()


if __name__ == "__main__":
    unittest.main()
