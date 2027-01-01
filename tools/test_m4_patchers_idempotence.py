#!/usr/bin/env python3
"""Offline idempotence and chaining test for M4.2/M4.3/M4.4 patchers:
  1. apply_m4_iceblock_patch.py
  2. apply_m4_trashcan_patch.py
  3. apply_m4_blackfootball_patch.py
Runs against a synthetic post-Brickhead tree matching the exact anchors in
tools/apply_m4_brickhead_patch.py.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def make_fixture(td: Path) -> None:
    (td / "tools").mkdir(parents=True)
    (td / "engine" / "mixedbag").mkdir(parents=True)
    (td / "third_party" / "PvZ-Portable" / "src" / "Lawn").mkdir(parents=True)

    for script in (
        "apply_m4_iceblock_patch.py",
        "apply_m4_trashcan_patch.py",
        "apply_m4_blackfootball_patch.py",
    ):
        shutil.copy2(ROOT / "tools" / script, td / "tools" / script)

    shutil.copy2(
        ROOT / "engine" / "mixedbag" / "MixedBagZombieSpecs.h",
        td / "engine" / "mixedbag" / "MixedBagZombieSpecs.h",
    )

    (td / "third_party" / "PvZ-Portable" / "src" / "ConstEnums.h").write_text(
        "\tSHIELDTYPE_DOOR = 1,\n"
        "\tHELMTYPE_TALLNUT = 9,\n"
        "\tHELMTYPE_BRICK = 11\n};\n"
        "\tZOMBIE_REDEYE_GARGANTUAR,\n"
        "\tZOMBIE_BRICKHEAD,\n"
        "\tNUM_ZOMBIE_TYPES,\n",
        encoding="utf-8",
    )

    (td / "third_party" / "PvZ-Portable" / "src" / "Lawn" / "Zombie.cpp").write_text(
        '#include "MixedBag/MixedBagConstants.h"\n'
        '\t{ .mZombieType = ZOMBIE_BRICKHEAD, .mReanimationType = REANIM_ZOMBIE, '
        '.mZombieValue = MixedBag::Brickhead::ZOMBIE_VALUE, '
        '.mStartingLevel = MixedBag::Brickhead::STARTING_LEVEL, '
        '.mFirstAllowedWave = MixedBag::Brickhead::FIRST_ALLOWED_WAVE, '
        '.mPickWeight = MixedBag::Brickhead::PICK_WEIGHT, '
        '.mZombieName = "BRICKHEAD_ZOMBIE" },\n};\n'
        '\tcase ZombieType::ZOMBIE_BRICKHEAD:\n'
        '\t\tLoadPlainZombieReanim();\n'
        '\t\tReanimShowPrefix("anim_brick", RENDER_GROUP_NORMAL);\n'
        '\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);\n'
        '\t\tmBodyHealth = MixedBag::Brickhead::BODY_HEALTH;\n'
        '\t\tmHelmType = HelmType::HELMTYPE_BRICK;\n'
        '\t\tmHelmHealth = MixedBag::Brickhead::HELM_HEALTH;\n'
        '\t\tbreak;\n'
        '\telse if (mHelmType == HelmType::HELMTYPE_BRICK)\n\t{\n'
        '\t\tGetTrackPosition("anim_brick", aPosX, aPosY);\n'
        '\t\tReanimShowPrefix("anim_brick", RENDER_GROUP_HIDDEN);\n'
        '\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);\n'
        '\t\taEffect = ParticleEffect::PARTICLE_ZOMBIE_BRICK;\n\t}\n',
        encoding="utf-8",
    )


class TestM4PatchersChainedIdempotence(unittest.TestCase):
    def test_m4_2_3_4_chain_and_double_apply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            make_fixture(td)
            for script in (
                "apply_m4_iceblock_patch.py",
                "apply_m4_trashcan_patch.py",
                "apply_m4_blackfootball_patch.py",
            ):
                for _ in range(2):
                    res = subprocess.run(
                        ["python3", f"tools/{script}"],
                        cwd=td,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(
                        res.returncode,
                        0,
                        f"{script} failed:\n{res.stdout}\n{res.stderr}",
                    )

            const_text = (
                td / "third_party" / "PvZ-Portable" / "src" / "ConstEnums.h"
            ).read_text(encoding="utf-8")
            zombie_text = (
                td / "third_party" / "PvZ-Portable" / "src" / "Lawn" / "Zombie.cpp"
            ).read_text(encoding="utf-8")

            for token in (
                "SHIELDTYPE_TRASHCAN = 2",
                "HELMTYPE_BLACKFOOTBALL = 10",
                "HELMTYPE_BRICK = 11",
                "HELMTYPE_ICEBLOCK = 12",
                "ZOMBIE_ICEBLOCK",
                "ZOMBIE_TRASHCAN",
                "ZOMBIE_BLACKFOOTBALL",
            ):
                self.assertIn(token, const_text)

            for token in (
                "ICEBLOCK_HELM_HEALTH",
                "TRASHCAN_SHIELD_HEALTH",
                "BLACKFOOTBALL_HELM_HEALTH",
                "GetTrackPosition(\"anim_ice\", aPosX, aPosY)",
            ):
                self.assertIn(token, zombie_text)


if __name__ == "__main__":
    unittest.main()
