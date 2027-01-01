#!/usr/bin/env python3
"""Apply the idempotent M4.2 ICEBLOCK_ZOMBIE vertical-slice patch to
third_party/PvZ-Portable after apply_m4_brickhead_patch.py has run.

All gameplay constants are sourced from engine/mixedbag/MixedBagZombieSpecs.h
(verified from PlantsVsZombies(1).exe Zombie::ZombieInitialize @ 0x00568CDE).

Note: uses REANIM_ZOMBIE as a safe compile-time stand-in until custom reanim
ID 151 is registered in Reanimator.cpp. Does not enable test spawning.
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

    # 1. Copy verified specs header into engine tree
    dst_dir = PORTABLE / "src" / "MixedBag"
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ENGINE / "MixedBagZombieSpecs.h", dst_dir / "MixedBagZombieSpecs.h")
    print("COPIED: src/MixedBag/MixedBagZombieSpecs.h")

    # 2. Extend HelmType and ZombieType enums (after Brickhead patch)
    patch(
        "src/ConstEnums.h",
        "\tHELMTYPE_BRICK = 11\n};",
        "\tHELMTYPE_BRICK = 11,\n\tHELMTYPE_ICEBLOCK = 12\n};",
        "HelmType::HELMTYPE_ICEBLOCK",
    )
    patch(
        "src/ConstEnums.h",
        "\tZOMBIE_BRICKHEAD,\n\tNUM_ZOMBIE_TYPES,",
        "\tZOMBIE_BRICKHEAD,\n\tZOMBIE_ICEBLOCK,\n\tNUM_ZOMBIE_TYPES,",
        "ZombieType::ZOMBIE_ICEBLOCK",
    )

    # 3. Include verified specs header in Zombie.cpp
    patch(
        "src/Lawn/Zombie.cpp",
        '#include "MixedBag/MixedBagConstants.h"',
        '#include "MixedBag/MixedBagConstants.h"\n#include "MixedBag/MixedBagZombieSpecs.h"',
        "Include MixedBagZombieSpecs.h",
    )

    # 4. Register ZOMBIE_ICEBLOCK definition (safe REANIM_ZOMBIE fallback until reanim 151 is wired)
    patch(
        "src/Lawn/Zombie.cpp",
        '\t{ .mZombieType = ZOMBIE_BRICKHEAD, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = MixedBag::Brickhead::ZOMBIE_VALUE, .mStartingLevel = MixedBag::Brickhead::STARTING_LEVEL, .mFirstAllowedWave = MixedBag::Brickhead::FIRST_ALLOWED_WAVE, .mPickWeight = MixedBag::Brickhead::PICK_WEIGHT, .mZombieName = "BRICKHEAD_ZOMBIE" },\n};',
        '\t{ .mZombieType = ZOMBIE_BRICKHEAD, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = MixedBag::Brickhead::ZOMBIE_VALUE, .mStartingLevel = MixedBag::Brickhead::STARTING_LEVEL, .mFirstAllowedWave = MixedBag::Brickhead::FIRST_ALLOWED_WAVE, .mPickWeight = MixedBag::Brickhead::PICK_WEIGHT, .mZombieName = "BRICKHEAD_ZOMBIE" },\n'
        '\t{ .mZombieType = ZOMBIE_ICEBLOCK, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::ICEBLOCK_VALUE, .mStartingLevel = mixedbag::zombie_specs::ICEBLOCK_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::ICEBLOCK_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::ICEBLOCK_PICK_WEIGHT, .mZombieName = "ICEBLOCK_ZOMBIE" },\n};',
        "Zombie definition ICEBLOCK_ZOMBIE",
    )

    # 5. Zombie::ZombieInitialize case (0x00568CDE..0x00568D60)
    patch(
        "src/Lawn/Zombie.cpp",
        """\tcase ZombieType::ZOMBIE_BRICKHEAD:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("anim_brick", RENDER_GROUP_NORMAL);
\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
\t\tmBodyHealth = MixedBag::Brickhead::BODY_HEALTH;
\t\tmHelmType = HelmType::HELMTYPE_BRICK;
\t\tmHelmHealth = MixedBag::Brickhead::HELM_HEALTH;
\t\tbreak;""",
        """\tcase ZombieType::ZOMBIE_BRICKHEAD:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("anim_brick", RENDER_GROUP_NORMAL);
\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_HIDDEN);
\t\tmBodyHealth = MixedBag::Brickhead::BODY_HEALTH;
\t\tmHelmType = HelmType::HELMTYPE_BRICK;
\t\tmHelmHealth = MixedBag::Brickhead::HELM_HEALTH;
\t\tbreak;

\tcase ZombieType::ZOMBIE_ICEBLOCK:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("anim_ice", RENDER_GROUP_NORMAL);
\t\tmHelmType = HelmType::HELMTYPE_ICEBLOCK;
\t\tmHelmHealth = mixedbag::zombie_specs::ICEBLOCK_HELM_HEALTH;
\t\tmZombieAttackRect = Rect(
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.x,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.y,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.w,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.h
\t\t);
\t\tbreak;""",
        "ZombieInitialize ICEBLOCK_ZOMBIE",
    )

    # 6. Zombie::DropHelm branch (0x00528926)
    patch(
        "src/Lawn/Zombie.cpp",
        """\telse if (mHelmType == HelmType::HELMTYPE_BRICK)
\t{
\t\tGetTrackPosition("anim_brick", aPosX, aPosY);
\t\tReanimShowPrefix("anim_brick", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);
\t\taEffect = ParticleEffect::PARTICLE_ZOMBIE_BRICK;
\t}""",
        """\telse if (mHelmType == HelmType::HELMTYPE_BRICK)
\t{
\t\tGetTrackPosition("anim_brick", aPosX, aPosY);
\t\tReanimShowPrefix("anim_brick", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);
\t\taEffect = ParticleEffect::PARTICLE_ZOMBIE_BRICK;
\t}
\telse if (mHelmType == HelmType::HELMTYPE_ICEBLOCK)
\t{
\t\tGetTrackPosition("anim_ice", aPosX, aPosY);
\t\tReanimShowPrefix("anim_ice", RENDER_GROUP_HIDDEN);
\t}""",
        "DropHelm HELMTYPE_ICEBLOCK",
    )

    # Post-checks
    const_text = (PORTABLE / "src" / "ConstEnums.h").read_text(encoding="utf-8")
    zombie_text = (PORTABLE / "src" / "Lawn" / "Zombie.cpp").read_text(encoding="utf-8")
    assert "HELMTYPE_ICEBLOCK = 12" in const_text
    assert "ZOMBIE_ICEBLOCK" in const_text
    assert "ICEBLOCK_HELM_HEALTH" in zombie_text
    assert "HELMTYPE_ICEBLOCK" in zombie_text
    print("OK: M4.2 ICEBLOCK_ZOMBIE patch verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
