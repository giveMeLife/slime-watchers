import json
import unittest


class SpriteSheetMetadataTests(unittest.TestCase):
    def test_sheet_catalog_has_three_rows_and_six_assets(self):
        from sprite_sheet import ROW_NAMES, COLUMN_NAMES

        self.assertEqual(len(ROW_NAMES), 3)
        self.assertEqual(len(COLUMN_NAMES), 6)
        self.assertEqual(ROW_NAMES[0], "Slime1")
        self.assertEqual(COLUMN_NAMES[0], "Idle")
        self.assertEqual(COLUMN_NAMES[-1], "Death")

    def test_state_mapping_matches_plugin_states(self):
        from sprite_sheet import STATE_TO_ASSET, STATE_TO_SEQUENCE

        self.assertEqual(STATE_TO_ASSET["idle"], "Idle")
        self.assertEqual(STATE_TO_ASSET["working"], "Walk")
        self.assertEqual(STATE_TO_ASSET["thinking"], "Idle")
        self.assertEqual(STATE_TO_ASSET["celebrating"], "Run")
        self.assertEqual(STATE_TO_ASSET["sleeping"], "Idle")
        self.assertEqual(STATE_TO_ASSET["error"], "Hurt")
        self.assertEqual(STATE_TO_SEQUENCE["idle"], [0, 1, 2, 1])

    def test_manifest_json_includes_expected_filenames_and_fields(self):
        from sprite_sheet import build_manifest

        manifest = build_manifest()
        self.assertEqual(manifest["pack_name"], "craftpix_slime_pack")
        self.assertEqual(manifest["rows"][0]["slug"], "slime1")
        self.assertEqual(manifest["rows"][0]["assets"][0]["filename"], "Slime1_Idle_without_shadow.png")
        self.assertEqual(manifest["rows"][2]["assets"][5]["filename"], "Slime3_Death_without_shadow.png")
        self.assertEqual(manifest["frame_count"], 6)
        self.assertEqual(manifest["cell_size"], 64)

    def test_manifest_round_trips_to_json(self):
        from sprite_sheet import build_manifest

        manifest = build_manifest()
        encoded = json.dumps(manifest, ensure_ascii=False, indent=2)
        decoded = json.loads(encoded)
        self.assertEqual(decoded["rows"][0]["assets"][3]["name"], "Attack")
        self.assertEqual(decoded["rows"][1]["assets"][2]["name"], "Run")

    def test_slice_plan_is_simple_for_pre_rendered_pack(self):
        from sprite_sheet import build_slice_plan

        plan = build_slice_plan(999, 777)
        self.assertEqual(plan["mode"], "pre-rendered-pack")
        self.assertEqual(plan["rows"], 3)
        self.assertEqual(plan["columns"], 6)
        self.assertEqual(plan["cell_size"], 64)

    def test_frame_refs_cover_every_asset(self):
        from sprite_sheet import iter_frame_refs

        refs = iter_frame_refs()
        self.assertEqual(len(refs), 18)
        self.assertEqual(refs[0].filename, "Slime1_Idle_without_shadow.png")
        self.assertEqual(refs[-1].filename, "Slime3_Death_without_shadow.png")


if __name__ == "__main__":
    unittest.main()
