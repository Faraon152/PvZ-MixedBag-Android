#!/usr/bin/env python3
"""Apply the idempotent M4.4 BLACKFOOTBALL_ZOMBIE vertical-slice patch to
third_party/PvZ-Portable after apply_m4_trashcan_patch.py has run.

All gameplay constants are sourced from engine/mixedbag/MixedBagZombieSpecs.h
(verified from PlantsVsZombies(1).exe Zombie::ZombieInitialize @ 0x005696F8).

Note: uses REANIM_ZOMBIE as a safe compile-time stand-in until custom reanim
ID 150 is registered in Reanimator.cpp. Does not enable test spawning.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine" / "mixedbag"
PORTABLE = ROOT / "third_party" / "PvZ-Portable"


def patch(rel: str, old: str, new: str, label: str) -> None:
    p = PORTABLE / rel
    text = p.read_text(encoding="utf-8")
    if new in text:
        print(f"SKIP (already applied): {label} [{rel}]")
        return
    if old not in text:
        raise RuntimeError(f"Anchor not found for {label} in {rel}")
    p.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"PATCHED: {label} [{rel}]")


def main() -> int:
    if not PORTABLE.is_dir():
        print(f"ERROR: engine directory not found: {PORTABLE}", file=sys.stderr)
        return 1

    # Ensure verified specs header is present
    dst_dir = PORTABLE / "src" / "MixedBag"
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ENGINE / "MixedBagZombieSpecs.h", dst_dir / "MixedBagZombieSpecs.h")

    # 1. Extend HelmType and ZombieType enums
    patch(
        "src/ConstEnums.h",
        "\tHELMTYPE_BRICK = 11,\n\tHELMTYPE_ICEBLOCK = 12\n};",
        "\tHELMTYPE_BLACKFOOTBALL = 10,\n\tHELMTYPE_BRICK = 11,\n\tHELMTYPE_ICEBLOCK = 12\n};",
        "HelmType::HELMTYPE_BLACKFOOTBALL",
    )
    patch(
        "src/ConstEnums.h",
        "\tZOMBIE_TRASHCAN,\n\tNUM_ZOMBIE_TYPES,",
        "\tZOMBIE_TRASHCAN,\n\tZOMBIE_BLACKFOOTBALL,\n\tNUM_ZOMBIE_TYPES,",
        "ZombieType::ZOMBIE_BLACKFOOTBALL",
    )

    # 2. Register ZOMBIE_BLACKFOOTBALL definition
    patch(
        "src/Lawn/Zombie.cpp",
        '\t{ .mZombieType = ZOMBIE_TRASHCAN, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::TRASHCAN_VALUE, .mStartingLevel = mixedbag::zombie_specs::TRASHCAN_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::TRASHCAN_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::TRASHCAN_PICK_WEIGHT, .mZombieName = "TRASHCAN_ZOMBIE" },\n};',
        '\t{ .mZombieType = ZOMBIE_TRASHCAN, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::TRASHCAN_VALUE, .mStartingLevel = mixedbag::zombie_specs::TRASHCAN_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::TRASHCAN_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::TRASHCAN_PICK_WEIGHT, .mZombieName = "TRASHCAN_ZOMBIE" },\n'
        '\t{ .mZombieType = ZOMBIE_BLACKFOOTBALL, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::BLACKFOOTBALL_VALUE, .mStartingLevel = mixedbag::zombie_specs::BLACKFOOTBALL_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::BLACKFOOTBALL_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::BLACKFOOTBALL_PICK_WEIGHT, .mZombieName = "BLACKFOOTBALL_ZOMBIE" },\n};',
        "Zombie definition BLACKFOOTBALL_ZOMBIE",
    )

    # 3. Zombie::ZombieInitialize case (0x005696F8..0x005697C1)
    patch(
        "src/Lawn/Zombie.cpp",
        """\tcase ZombieType::ZOMBIE_TRASHCAN:
\t\tLoadPlainZombieReanim();
\t\tmShieldType = ShieldType::SHIELDTYPE_TRASHCAN;
\t\tmShieldHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tbreak;""",
        """\tcase ZombieType::ZOMBIE_TRASHCAN:
\t\tLoadPlainZombieReanim();
\t\tmShieldType = ShieldType::SHIELDTYPE_TRASHCAN;
\t\tmShieldHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tbreak;

\tcase ZombieType::ZOMBIE_BLACKFOOTBALL:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
\t\tmHelmType = HelmType::HELMTYPE_BLACKFOOTBALL;
\t\tmHelmHealth = mixedbag::zombie_specs::BLACKFOOTBALL_HELM_HEALTH;
\t\tmZombieRect = Rect(
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.x,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.y,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.w,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.h
\t\t);
\t\tbreak;""",
        "ZombieInitialize BLACKFOOTBALL_ZOMBIE",
    )

    const_text = (PORTABLE / "src" / "ConstEnums.h").read_text(encoding="utf-8")
    zombie_text = (PORTABLE / "src" / "Lawn" / "Zombie.cpp").read_text(encoding="utf-8")
    assert "HELMTYPE_BLACKFOOTBALL = 10" in const_text
    assert "ZOMBIE_BLACKFOOTBALL" in const_text
    assert "BLACKFOOTBALL_HELM_HEALTH" in zombie_text
    print("OK: M4.4 BLACKFOOTBALL_ZOMBIE patch verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
