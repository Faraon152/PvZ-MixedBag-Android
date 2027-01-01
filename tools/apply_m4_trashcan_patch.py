#!/usr/bin/env python3
"""Apply the idempotent M4.3 TRASHCAN_ZOMBIE vertical-slice patch to
third_party/PvZ-Portable after apply_m4_iceblock_patch.py has run.

All gameplay constants are sourced from engine/mixedbag/MixedBagZombieSpecs.h
(verified from PlantsVsZombies(1).exe Zombie::ZombieInitialize @ 0x00568DB4).
Does not enable test spawning.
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

    # 1. Add ZOMBIE_TRASHCAN enum (after ZOMBIE_ICEBLOCK)
    patch(
        "src/ConstEnums.h",
        "\tZOMBIE_ICEBLOCK,\n\tNUM_ZOMBIE_TYPES,",
        "\tZOMBIE_ICEBLOCK,\n\tZOMBIE_TRASHCAN,\n\tNUM_ZOMBIE_TYPES,",
        "ZombieType::ZOMBIE_TRASHCAN",
    )

    # 2. Add SHIELDTYPE_TRASHCAN = 2 constant only if missing (vanilla uses SHIELDTYPE_DOOR=1)
    const_text = (PORTABLE / "src" / "ConstEnums.h").read_text(encoding="utf-8")
    if "SHIELDTYPE_TRASHCAN" not in const_text:
        if "\tSHIELDTYPE_DOOR," in const_text:
            patch(
                "src/ConstEnums.h",
                "\tSHIELDTYPE_DOOR,",
                "\tSHIELDTYPE_DOOR,\n\tSHIELDTYPE_TRASHCAN = 2,",
                "ShieldType::SHIELDTYPE_TRASHCAN",
            )
        elif "\tSHIELDTYPE_DOOR = 1," in const_text:
            patch(
                "src/ConstEnums.h",
                "\tSHIELDTYPE_DOOR = 1,",
                "\tSHIELDTYPE_DOOR = 1,\n\tSHIELDTYPE_TRASHCAN = 2,",
                "ShieldType::SHIELDTYPE_TRASHCAN",
            )
        else:
            print("NOTE: ShieldType anchor not matched; verify SHIELDTYPE_TRASHCAN manually in ConstEnums.h")

    # 3. Register ZOMBIE_TRASHCAN definition (REANIM_ZOMBIE = 22 matches EXE!)
    patch(
        "src/Lawn/Zombie.cpp",
        '\t{ .mZombieType = ZOMBIE_ICEBLOCK, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::ICEBLOCK_VALUE, .mStartingLevel = mixedbag::zombie_specs::ICEBLOCK_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::ICEBLOCK_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::ICEBLOCK_PICK_WEIGHT, .mZombieName = "ICEBLOCK_ZOMBIE" },\n};',
        '\t{ .mZombieType = ZOMBIE_ICEBLOCK, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::ICEBLOCK_VALUE, .mStartingLevel = mixedbag::zombie_specs::ICEBLOCK_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::ICEBLOCK_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::ICEBLOCK_PICK_WEIGHT, .mZombieName = "ICEBLOCK_ZOMBIE" },\n'
        '\t{ .mZombieType = ZOMBIE_TRASHCAN, .mReanimationType = REANIM_ZOMBIE, .mZombieValue = mixedbag::zombie_specs::TRASHCAN_VALUE, .mStartingLevel = mixedbag::zombie_specs::TRASHCAN_STARTING_LEVEL, .mFirstAllowedWave = mixedbag::zombie_specs::TRASHCAN_FIRST_ALLOWED_WAVE, .mPickWeight = mixedbag::zombie_specs::TRASHCAN_PICK_WEIGHT, .mZombieName = "TRASHCAN_ZOMBIE" },\n};',
        "Zombie definition TRASHCAN_ZOMBIE",
    )

    # 4. Zombie::ZombieInitialize case (0x00568DB4..0x00568DF8)
    patch(
        "src/Lawn/Zombie.cpp",
        """\tcase ZombieType::ZOMBIE_ICEBLOCK:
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
        """\tcase ZombieType::ZOMBIE_ICEBLOCK:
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
\t\tbreak;

\tcase ZombieType::ZOMBIE_TRASHCAN:
\t\tLoadPlainZombieReanim();
\t\tmShieldType = ShieldType::SHIELDTYPE_TRASHCAN;
\t\tmShieldHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tbreak;""",
        "ZombieInitialize TRASHCAN_ZOMBIE",
    )

    const_text = (PORTABLE / "src" / "ConstEnums.h").read_text(encoding="utf-8")
    zombie_text = (PORTABLE / "src" / "Lawn" / "Zombie.cpp").read_text(encoding="utf-8")
    assert "ZOMBIE_TRASHCAN" in const_text
    assert "TRASHCAN_SHIELD_HEALTH" in zombie_text
    print("OK: M4.3 TRASHCAN_ZOMBIE patch verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
