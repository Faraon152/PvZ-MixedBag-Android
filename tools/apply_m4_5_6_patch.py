#!/usr/bin/env python3
"""Apply the idempotent M4.5 (VIMPIRE, SCOUT) and M4.6 (BARREL_ROLLER, BARREL)
vertical-slice patches to third_party/PvZ-Portable after apply_m4_blackfootball_patch.py.

All gameplay constants come from engine/mixedbag/MixedBagZombieSpecs.h
(verified from PlantsVsZombies(1).exe Zombie::ZombieInitialize jump table 0x0056B6F0).
Does not enable test spawning. Uses REANIM_ZOMBIE as a safe compile-time stand-in
until custom reanim IDs 170/171/174/175/176 are wired in Reanimator.cpp (Stage 5).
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

    dst_dir = PORTABLE / "src" / "MixedBag"
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ENGINE / "MixedBagZombieSpecs.h", dst_dir / "MixedBagZombieSpecs.h")

    # 1. Extend ZombieType enum (after ZOMBIE_BLACKFOOTBALL)
    patch(
        "src/ConstEnums.h",
        "\tZOMBIE_BLACKFOOTBALL,\n\tNUM_ZOMBIE_TYPES,",
        "\tZOMBIE_BLACKFOOTBALL,\n"
        "\tZOMBIE_VIMPIRE,\n"
        "\tZOMBIE_SCOUT,\n"
        "\tZOMBIE_BARREL_ROLLER,\n"
        "\tZOMBIE_BARREL,\n"
        "\tNUM_ZOMBIE_TYPES,",
        "ZombieType::VIMPIRE/SCOUT/BARREL_ROLLER/BARREL",
    )

    # 2. Register definitions in gZombieDefs[]
    patch(
        "src/Lawn/Zombie.cpp",
        '\t{ .mZombieType = ZOMBIE_BLACKFOOTBALL, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::BLACKFOOTBALL_VALUE, .mStartingLevel = mixedbag::zombie_specs::BLACKFOOTBALL_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::BLACKFOOTBALL_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::BLACKFOOTBALL_PICK_WEIGHT, .mZombieName = "BLACKFOOTBALL_ZOMBIE" },\n};',
        '\t{ .mZombieType = ZOMBIE_BLACKFOOTBALL, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::BLACKFOOTBALL_VALUE, .mStartingLevel = mixedbag::zombie_specs::BLACKFOOTBALL_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::BLACKFOOTBALL_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::BLACKFOOTBALL_PICK_WEIGHT, .mZombieName = "BLACKFOOTBALL_ZOMBIE" },\n'
        '\t{ .mZombieType = ZOMBIE_VIMPIRE, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::VIMPIRE_VALUE, .mStartingLevel = mixedbag::zombie_specs::VIMPIRE_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::VIMPIRE_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::VIMPIRE_PICK_WEIGHT, .mZombieName = "VIMPIRE" },\n'
        '\t{ .mZombieType = ZOMBIE_SCOUT, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::SCOUT_VALUE, .mStartingLevel = mixedbag::zombie_specs::SCOUT_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::SCOUT_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::SCOUT_PICK_WEIGHT, .mZombieName = "SCOUT" },\n'
        '\t{ .mZombieType = ZOMBIE_BARREL_ROLLER, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::BARREL_ROLLER_VALUE, .mStartingLevel = mixedbag::zombie_specs::BARREL_ROLLER_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::BARREL_ROLLER_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::BARREL_ROLLER_PICK_WEIGHT, .mZombieName = "BARREL_ROLLER_ZOMBIE" },\n'
        '\t{ .mZombieType = ZOMBIE_BARREL, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::BARREL_VALUE, .mStartingLevel = mixedbag::zombie_specs::BARREL_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::BARREL_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::BARREL_PICK_WEIGHT, .mZombieName = "BARREL" },\n};',
        "Zombie definitions M4.5/M4.6",
    )

    # 3. Zombie::ZombieInitialize cases
    patch(
        "src/Lawn/Zombie.cpp",
        """\tcase ZombieType::ZOMBIE_BLACKFOOTBALL:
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
        """\tcase ZombieType::ZOMBIE_BLACKFOOTBALL:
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
\t\tbreak;

\tcase ZombieType::ZOMBIE_VIMPIRE:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::VIMPIRE_BODY_HEALTH;
\t\tbreak;

\tcase ZombieType::ZOMBIE_SCOUT:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::SCOUT_BODY_HEALTH_DEFAULT;
\t\tbreak;

\tcase ZombieType::ZOMBIE_BARREL_ROLLER:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("warning", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("front", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("side", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("barrelshadow", RENDER_GROUP_HIDDEN);
\t\tbreak;

\tcase ZombieType::ZOMBIE_BARREL:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::BARREL_BODY_HEALTH;
\t\tmZombieRect = Rect(
\t\t\tmixedbag::zombie_specs::BARREL_BODY_RECT.x,
\t\t\tmixedbag::zombie_specs::BARREL_BODY_RECT.y,
\t\t\tmixedbag::zombie_specs::BARREL_BODY_RECT.w,
\t\t\tmixedbag::zombie_specs::BARREL_BODY_RECT.h
\t\t);
\t\tmZombieAttackRect = Rect(
\t\t\tmixedbag::zombie_specs::BARREL_ATTACK_RECT.x,
\t\t\tmixedbag::zombie_specs::BARREL_ATTACK_RECT.y,
\t\t\tmixedbag::zombie_specs::BARREL_ATTACK_RECT.w,
\t\t\tmixedbag::zombie_specs::BARREL_ATTACK_RECT.h
\t\t);
\t\tbreak;""",
        "ZombieInitialize M4.5/M4.6",
    )

    const_text = (PORTABLE / "src" / "ConstEnums.h").read_text(encoding="utf-8")
    zombie_text = (PORTABLE / "src" / "Lawn" / "Zombie.cpp").read_text(encoding="utf-8")
    for token in ("ZOMBIE_VIMPIRE", "ZOMBIE_SCOUT", "ZOMBIE_BARREL_ROLLER", "ZOMBIE_BARREL"):
        assert token in const_text
    for token in ("VIMPIRE_BODY_HEALTH", "SCOUT_BODY_HEALTH_DEFAULT", "BARREL_BODY_HEALTH"):
        assert token in zombie_text
    print("OK: M4.5/M4.6 patch verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
