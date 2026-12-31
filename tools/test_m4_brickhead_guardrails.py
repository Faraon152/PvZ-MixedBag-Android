#!/usr/bin/env python3
"""Guardrails for provisional Brickhead code and its wired engine paths."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BrickheadGuardrailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.constants = (ROOT / "engine/mixedbag/MixedBagConstants.h").read_text()
        cls.patcher = (ROOT / "tools/apply_m4_brickhead_patch.py").read_text()

    def test_test_spawn_is_disabled(self):
        self.assertIn("ENABLE_PHONE_TEST_SPAWN = false", self.constants)
        self.assertIn("ENABLE_PHONE_TEST_SPAWN &&", self.patcher)

    def test_unverified_balance_values_are_marked(self):
        for marker in (
            "TODO(RE): recover exact brick helmet health",
            "TODO(RE): recover exact Brickhead body health",
            "TODO(RE): verify the original thresholds",
            "TODO(RE): recover wave availability",
        ):
            self.assertIn(marker, self.constants)

    def test_brickhead_uses_verified_exe_constants(self):
        self.assertIn("HELM_HEALTH = 2200", self.constants)
        self.assertIn("STARTING_LEVEL = 6", self.constants)
        self.assertIn("FIRST_ALLOWED_WAVE = 10", self.constants)
        self.assertIn("PICK_WEIGHT = 1500", self.constants)
        self.assertIn("ZOMBIE_VALUE = 7", self.constants)

    def test_brickhead_type_and_armor_are_wired(self):
        for marker in (
            'HELMTYPE_BRICK = 11',
            '"ZOMBIE_BRICKHEAD"',
            '"Brickhead initialization"',
            '"Brick armor damage thresholds"',
            '"Brick damage stage images"',
            '"Brick armor drop"',
        ):
            self.assertIn(marker, self.patcher)

    def test_brickhead_visual_and_audio_resources_are_registered(self):
        for marker in (
            '"Brick image declarations"',
            '"Brick image definitions"',
            '"Brick image extraction"',
            '"Brick hit Foley"',
            '"Brick sound extraction"',
            '"ZombieBrick particle"',
            '"Brick impact sound"',
        ):
            self.assertIn(marker, self.patcher)

    def test_balloon_water_pop_uses_track_guard_and_vanilla_fallback(self):
        self.assertIn('"Balloon water-pop animation"', self.patcher)
        self.assertIn('TrackExists("anim_waterpop")', self.patcher)
        self.assertIn('PlayZombieReanim("anim_waterpop"', self.patcher)
        self.assertIn('PlayZombieReanim("anim_pop"', self.patcher)

    def test_balloon_water_pop_is_limited_to_pool_rows(self):
        marker = '"Balloon water-pop animation"'
        section = self.patcher.split(marker, 1)[0][-900:]
        self.assertIn("PlantRowType::PLANTROW_POOL", section)

    def test_imp_water_tracks_have_presence_checks_and_vanilla_fallbacks(self):
        self.assertIn('"Water-specific eating animation"', self.patcher)
        self.assertIn('TrackExists("anim_eat_water")', self.patcher)
        self.assertIn('PlayZombieReanim("anim_eat_water"', self.patcher)
        self.assertIn('PlayZombieReanim("anim_eat"', self.patcher)
        self.assertIn('"Water-specific Imp landing animation"', self.patcher)
        self.assertIn('TrackExists("anim_land_water")', self.patcher)
        self.assertIn('PlayZombieReanim("anim_land_water"', self.patcher)
        self.assertIn('PlayZombieReanim("anim_land"', self.patcher)

    def test_no_fake_test_spawn_is_enabled_by_patcher(self):
        self.assertNotIn("ENABLE_PHONE_TEST_SPAWN = true", self.patcher)
        self.assertNotIn("ENABLE_PHONE_TEST_SPAWN = true", self.constants)


if __name__ == "__main__":
    unittest.main()
