#!/usr/bin/env python3
"""Guardrail tests verifying engine/mixedbag/MixedBagZombieSpecs.h matches
engine/mixedbag/data/mixedbag_defs.json and verified Zombie::ZombieInitialize
switch-table constants (0x0056B6F0) for Mixed Bag 1.0.4 M4.2+ vertical slices.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


def resolve_repo_file(rel_path: str) -> Path:
    candidates = [
        Path(rel_path),
        Path(__file__).resolve().parent.parent / rel_path,
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(f"Could not locate {rel_path}")


def parse_int_constants(header_text: str) -> dict[str, int]:
    pattern = re.compile(
        r"inline\s+constexpr\s+int32_t\s+([A-Z0-9_]+)\s*=\s*(-?\d+)\s*;"
    )
    return {m.group(1): int(m.group(2)) for m in pattern.finditer(header_text)}


def parse_float_constants(header_text: str) -> dict[str, float]:
    pattern = re.compile(
        r"inline\s+constexpr\s+float\s+([A-Z0-9_]+)\s*=\s*([0-9]+\.[0-9]+)f\s*;"
    )
    return {m.group(1): float(m.group(2)) for m in pattern.finditer(header_text)}


class TestMixedBagZombieSpecsGuardrails(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.header_path = resolve_repo_file("engine/mixedbag/MixedBagZombieSpecs.h")
        cls.defs_path = resolve_repo_file("engine/mixedbag/data/mixedbag_defs.json")
        cls.header_text = cls.header_path.read_text(encoding="utf-8")
        cls.ints = parse_int_constants(cls.header_text)
        cls.floats = parse_float_constants(cls.header_text)
        defs = json.loads(cls.defs_path.read_text(encoding="utf-8"))
        cls.zombies_by_type = {
            e["mZombieType"]: e for e in defs["tables"]["gZombieDefs"]["entries"]
        }

    def test_iceblock_matches_exe_and_json(self) -> None:
        z = self.zombies_by_type[10]
        self.assertEqual(z["mZombieName"], "ICEBLOCK_ZOMBIE")
        self.assertEqual(self.ints["ICEBLOCK_TYPE"], 10)
        self.assertEqual(self.ints["ICEBLOCK_HELM_TYPE"], 12)
        self.assertEqual(self.ints["ICEBLOCK_HELM_HEALTH"], 1100)
        self.assertEqual(self.ints["ICEBLOCK_REANIM_ID"], z["mReanimationType"])
        self.assertEqual(self.ints["ICEBLOCK_VALUE"], z["mZombieValue"])
        self.assertEqual(self.ints["ICEBLOCK_STARTING_LEVEL"], z["mStartingLevel"])
        self.assertEqual(self.ints["ICEBLOCK_FIRST_ALLOWED_WAVE"], z["mFirstAllowedWave"])
        self.assertEqual(self.ints["ICEBLOCK_PICK_WEIGHT"], z["mPickWeight"])
        self.assertEqual(self.ints["ICEBLOCK_SPAWN_PHASE"], 100)
        self.assertIn("ICEBLOCK_ATTACK_RECT = {10, 0, 50, 115}", self.header_text)

    def test_trashcan_matches_exe_and_json(self) -> None:
        z = self.zombies_by_type[12]
        self.assertEqual(z["mZombieName"], "TRASHCAN_ZOMBIE")
        self.assertEqual(self.ints["TRASHCAN_TYPE"], 12)
        self.assertEqual(self.ints["TRASHCAN_SHIELD_TYPE"], 2)
        self.assertEqual(self.ints["TRASHCAN_SHIELD_HEALTH"], 1600)
        self.assertEqual(self.ints["TRASHCAN_REANIM_ID"], z["mReanimationType"])
        self.assertEqual(self.ints["TRASHCAN_VALUE"], z["mZombieValue"])
        self.assertEqual(self.ints["TRASHCAN_STARTING_LEVEL"], z["mStartingLevel"])
        self.assertEqual(self.ints["TRASHCAN_FIRST_ALLOWED_WAVE"], z["mFirstAllowedWave"])
        self.assertEqual(self.ints["TRASHCAN_PICK_WEIGHT"], z["mPickWeight"])
        self.assertEqual(self.ints["TRASHCAN_SPAWN_PHASE"], 102)

    def test_blackfootball_matches_exe_and_json(self) -> None:
        z = self.zombies_by_type[31]
        self.assertEqual(z["mZombieName"], "BLACKFOOTBALL_ZOMBIE")
        self.assertEqual(self.ints["BLACKFOOTBALL_TYPE"], 31)
        self.assertEqual(self.ints["BLACKFOOTBALL_HELM_TYPE"], 10)
        self.assertEqual(self.ints["BLACKFOOTBALL_HELM_HEALTH"], 1200)
        self.assertEqual(self.ints["BLACKFOOTBALL_REANIM_ID"], z["mReanimationType"])
        self.assertEqual(self.ints["BLACKFOOTBALL_VALUE"], z["mZombieValue"])
        self.assertEqual(self.ints["BLACKFOOTBALL_STARTING_LEVEL"], z["mStartingLevel"])
        self.assertEqual(self.ints["BLACKFOOTBALL_FIRST_ALLOWED_WAVE"], z["mFirstAllowedWave"])
        self.assertEqual(self.ints["BLACKFOOTBALL_PICK_WEIGHT"], z["mPickWeight"])
        self.assertEqual(self.ints["BLACKFOOTBALL_SPAWN_PHASE"], 96)
        self.assertEqual(self.ints["BLACKFOOTBALL_FIELD_0X44"], 6)
        self.assertIn("BLACKFOOTBALL_BODY_RECT = {50, 0, 57, 115}", self.header_text)

    def test_vimpire_scout_and_barrel_pair_match_exe(self) -> None:
        self.assertEqual(self.ints["VIMPIRE_BODY_HEALTH"], 620)
        self.assertEqual(self.ints["VIMPIRE_REANIM_ID"], self.zombies_by_type[9]["mReanimationType"])

        self.assertEqual(self.ints["SCOUT_BODY_HEALTH_DEFAULT"], 230)
        self.assertEqual(self.ints["SCOUT_BODY_HEALTH_ALT"], 70)
        self.assertEqual(self.ints["SCOUT_FIRE_REANIM_ID"], 171)
        self.assertAlmostEqual(self.floats["SCOUT_FIRE_FPS"], 15.0)
        self.assertAlmostEqual(self.floats["SCOUT_FIRE_OFFSET_X"], 5.0)
        self.assertAlmostEqual(self.floats["SCOUT_FIRE_OFFSET_Y"], 65.0)

        self.assertEqual(self.ints["BARREL_ROLLER_REANIM_ID"], self.zombies_by_type[25]["mReanimationType"])
        self.assertEqual(self.ints["BARREL_BODY_HEALTH"], 1300)
        self.assertEqual(self.ints["BARREL_REANIM_ID"], self.zombies_by_type[41]["mReanimationType"])
        self.assertAlmostEqual(self.floats["BARREL_ROLL_FPS"], 10.0)


if __name__ == "__main__":
    unittest.main()
