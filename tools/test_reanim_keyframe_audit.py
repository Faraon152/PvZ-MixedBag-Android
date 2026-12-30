#!/usr/bin/env python3
"""Host regression tests for the detailed reanimation delta audit."""
import unittest

from audit_reanim_track_deltas import compare_one, signature_from_xml


class ReanimationAuditTests(unittest.TestCase):
    def test_xml_parser_keeps_track_keyframe_values(self):
        raw = b"""
        <fps>12</fps>
        <track><name>anim_brick</name>
          <t><x>1</x><y>2</y><i>IMAGE_REANIM_ZOMBIE_BRICK1</i></t>
          <t><x>3</x><a>0.5</a></t>
        </track>
        """
        parsed = signature_from_xml(raw)
        self.assertEqual(parsed["fps"], 12.0)
        self.assertEqual(len(parsed["tracks"]["anim_brick"]), 2)
        self.assertIn(("i", "IMAGE_REANIM_ZOMBIE_BRICK1"), parsed["tracks"]["anim_brick"][0])

    def test_compare_reports_added_removed_and_changed_tracks(self):
        vanilla = {
            "fps": 12.0,
            "tracks": {
                "anim_body": [(("x", 1.0), ("y", 2.0))],
                "anim_bucket": [(("x", 4.0),)],
            },
        }
        mixed = {
            "fps": 15.0,
            "tracks": {
                "anim_body": [(("x", 5.0), ("y", 2.0))],
                "anim_brick": [(("x", 7.0),)],
            },
        }
        row = compare_one("zombie", mixed, vanilla)
        self.assertTrue(row["fps_changed"])
        self.assertEqual(row["added_tracks"], ["anim_brick"])
        self.assertEqual(row["removed_tracks"], ["anim_bucket"])
        self.assertEqual(row["changed_tracks"][0]["track"], "anim_body")
        self.assertEqual(row["changed_tracks"][0]["changed_fields"], ["x"])
        self.assertEqual(row["changed_tracks"][0]["keyframes_changed"], 1)

    def test_float_noise_is_normalized(self):
        raw = b"<fps>12.00000001</fps><track><name>body</name><t><x>1.00000001</x></t></track>"
        parsed = signature_from_xml(raw)
        self.assertEqual(parsed["fps"], 12.0)
        self.assertEqual(parsed["tracks"]["body"][0], (("x", 1.0),))


if __name__ == "__main__":
    unittest.main()
