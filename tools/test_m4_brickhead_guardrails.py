#!/usr/bin/env python3
"""Guardrails for provisional Brickhead code: never enable guessed balance."""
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

    def test_brickhead_cannot_enter_random_wave_pool_yet(self):
        self.assertIn("STARTING_LEVEL = 99", self.constants)
        self.assertIn("PICK_WEIGHT = 0", self.constants)

    def test_no_fake_test_spawn_is_enabled_by_patcher(self):
        self.assertNotIn("ENABLE_PHONE_TEST_SPAWN = true", self.patcher)
        self.assertNotIn("ENABLE_PHONE_TEST_SPAWN = true", self.constants)


if __name__ == "__main__":
    unittest.main()
