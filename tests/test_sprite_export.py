import json
import unittest


class SpriteExportTests(unittest.TestCase):
    def test_export_manifest_contains_all_asset_rows(self):
        from sprite_sheet import build_manifest

        manifest = build_manifest()
        self.assertEqual(len(manifest["rows"]), 3)
        self.assertEqual(len(manifest["rows"][0]["assets"]), 6)
        self.assertEqual(manifest["rows"][0]["assets"][0]["filename"], "Slime1_Idle_without_shadow.png")

    def test_export_files_plan_names_all_frames(self):
        from sprite_sheet import iter_frame_refs

        names = [ref.filename for ref in iter_frame_refs()]
        self.assertEqual(len(names), 18)
        self.assertIn("Slime2_Run_without_shadow.png", names)
        self.assertIn("Slime3_Death_without_shadow.png", names)

    def test_manifest_is_json_serializable(self):
        from sprite_sheet import build_manifest

        manifest = build_manifest()
        encoded = json.dumps(manifest, ensure_ascii=False)
        self.assertIn("craftpix_slime_pack", encoded)
        self.assertIn("CraftPix", encoded)


if __name__ == "__main__":
    unittest.main()
