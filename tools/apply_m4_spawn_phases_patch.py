#!/usr/bin/env python3
"""Wire verified Mixed Bag 1.0.4 spawn phases and guarded Stage 5 SCOUT fire attachment
into Zombie::ZombieInitialize() in third_party/PvZ-Portable/src/Lawn/Zombie.cpp:
- ZOMBIE_ICEBLOCK: mZombiePhase = 100 (IceblockSpawnSpec::kSpawnPhase)
- ZOMBIE_TRASHCAN: mZombiePhase = 102 (TrashcanSpawnSpec::kSpawnPhase)
- ZOMBIE_BLACKFOOTBALL: mZombiePhase = 96 (BlackfootballSpawnSpec::kSpawnPhase)
- ZOMBIE_SCOUT: #ifdef MIXEDBAG_STAGE5_ASSETS_PACKED fire attach (reanim 171, (5, 65))

Must run after apply_m4_trashcan_shield_hooks_patch.py and apply_m4_barrel_hooks_patch.py.
Idempotent.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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

    # 1. ZOMBIE_ICEBLOCK spawn phase = 100
    patch(
        "src/Lawn/Zombie.cpp",
        """\t\tmZombieAttackRect = Rect(
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.x,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.y,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.w,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.h
\t\t);
\t\tbreak;""",
        """\t\tmZombieAttackRect = Rect(
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.x,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.y,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.w,
\t\t\tmixedbag::zombie_specs::ICEBLOCK_ATTACK_RECT.h
\t\t);
\t\tmZombiePhase = static_cast<ZombiePhase>(mixedbag::runtime::IceblockSpawnSpec::kSpawnPhase);
\t\tbreak;""",
        "ZombieInitialize ICEBLOCK phase 100",
    )

    # 2. ZOMBIE_TRASHCAN spawn phase = 102
    patch(
        "src/Lawn/Zombie.cpp",
        """\tcase ZombieType::ZOMBIE_TRASHCAN:
\t\tLoadPlainZombieReanim();
\t\tmShieldType = ShieldType::SHIELDTYPE_TRASHCAN;
\t\tmShieldHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tmShieldMaxHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tbreak;""",
        """\tcase ZombieType::ZOMBIE_TRASHCAN:
\t\tLoadPlainZombieReanim();
\t\tmShieldType = ShieldType::SHIELDTYPE_TRASHCAN;
\t\tmShieldHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tmShieldMaxHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tmZombiePhase = static_cast<ZombiePhase>(mixedbag::runtime::TrashcanSpawnSpec::kSpawnPhase);
\t\tbreak;""",
        "ZombieInitialize TRASHCAN phase 102",
    )

    # 3. ZOMBIE_BLACKFOOTBALL spawn phase = 96
    patch(
        "src/Lawn/Zombie.cpp",
        """\t\tmZombieRect = Rect(
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.x,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.y,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.w,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.h
\t\t);
\t\tbreak;""",
        """\t\tmZombieRect = Rect(
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.x,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.y,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.w,
\t\t\tmixedbag::zombie_specs::BLACKFOOTBALL_BODY_RECT.h
\t\t);
\t\tmZombiePhase = static_cast<ZombiePhase>(mixedbag::runtime::BlackfootballSpawnSpec::kSpawnPhase);
\t\tbreak;""",
        "ZombieInitialize BLACKFOOTBALL phase 96",
    )

    # 4. ZOMBIE_SCOUT guarded fire attachment (reanim 171, offset (5, 65))
    patch(
        "src/Lawn/Zombie.cpp",
        """\tcase ZombieType::ZOMBIE_SCOUT:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::SCOUT_BODY_HEALTH_DEFAULT;
\t\tbreak;""",
        """\tcase ZombieType::ZOMBIE_SCOUT:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::SCOUT_BODY_HEALTH_DEFAULT;
#ifdef MIXEDBAG_STAGE5_ASSETS_PACKED
\t\tAddAttachedReanim(
\t\t\tmixedbag::runtime::ScoutFireSpec::kAttachOffsetX,
\t\t\tmixedbag::runtime::ScoutFireSpec::kAttachOffsetY,
\t\t\tstatic_cast<ReanimationType>(mixedbag::runtime::ScoutFireSpec::kFireReanimId)
\t\t);
#endif
\t\tbreak;""",
        "ZombieInitialize SCOUT guarded fire attach",
    )

    zombie_text = (PORTABLE / "src/Lawn/Zombie.cpp").read_text(encoding="utf-8")
    for token in (
        "IceblockSpawnSpec::kSpawnPhase",
        "TrashcanSpawnSpec::kSpawnPhase",
        "BlackfootballSpawnSpec::kSpawnPhase",
        "ScoutFireSpec::kFireReanimId",
    ):
        assert token in zombie_text, f"Missing token: {token}"
    print("OK: All verified M4 spawn phases & SCOUT hook applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
