#!/usr/bin/env python3
"""Wire verified M4.6 BARREL_ROLLER (25) and BARREL (41) runtime hooks into
third_party/PvZ-Portable/src/Lawn/Zombie.cpp:
1. Set mZombiePhase = 103 (BarrelLinkSpec::kRollerPhase) for ZOMBIE_BARREL_ROLLER
   and mZombiePhase = 104 (BarrelLinkSpec::kBarrelPhase) for ZOMBIE_BARREL in ZombieInitialize().
2. Wire ZOMBIE_BARREL destruction hook into Zombie::DieNoLoot() matching 0x00611380:
   plays foley 23 and (once Stage 5 assets are packed) spawns particle 115 at
   (mPosX + mWidth/2 - 30, mPosY + mHeight/2) with render order 400000.

Must run after apply_m4_5_6_patch.py and apply_m4_combat_hooks_patch.py. Idempotent.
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

    # 1. Verified spawn phases from 0x0086D0C0 (roller=103, barrel=104)
    old_init = """\tcase ZombieType::ZOMBIE_BARREL_ROLLER:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("warning", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("front", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("side", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("barrelshadow", RENDER_GROUP_HIDDEN);
\t\tbreak;

\tcase ZombieType::ZOMBIE_BARREL:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::BARREL_BODY_HEALTH;"""

    new_init = """\tcase ZombieType::ZOMBIE_BARREL_ROLLER:
\t\tLoadPlainZombieReanim();
\t\tReanimShowPrefix("warning", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("front", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("side", RENDER_GROUP_HIDDEN);
\t\tReanimShowPrefix("barrelshadow", RENDER_GROUP_HIDDEN);
\t\tmZombiePhase = static_cast<ZombiePhase>(mixedbag::runtime::BarrelLinkSpec::kRollerPhase);
\t\tbreak;

\tcase ZombieType::ZOMBIE_BARREL:
\t\tLoadPlainZombieReanim();
\t\tmBodyHealth = mixedbag::zombie_specs::BARREL_BODY_HEALTH;
\t\tmZombiePhase = static_cast<ZombiePhase>(mixedbag::runtime::BarrelLinkSpec::kBarrelPhase);"""

    patch("src/Lawn/Zombie.cpp", old_init, new_init, "ZombieInitialize BARREL/BARREL_ROLLER phases")

    # 2. Destruction hook matching 0x00611380 in Zombie::DieNoLoot()
    old_die = """\tif (mZombieType == ZombieType::ZOMBIE_BOSS)
\t{
\t\tBossDie();
\t}"""

    new_die = """\tif (mZombieType == ZombieType::ZOMBIE_BOSS)
\t{
\t\tBossDie();
\t}
\tif (mZombieType == ZombieType::ZOMBIE_BARREL)
\t{
\t\tmApp->PlayFoley(static_cast<FoleyType>(mixedbag::runtime::BarrelLinkSpec::kBarrelFoleyExplode));
#ifdef MIXEDBAG_STAGE5_ASSETS_PACKED
\t\tfloat aPosX = mPosX + static_cast<float>(mWidth) * 0.5f - 30.0f;
\t\tfloat aPosY = mPosY + static_cast<float>(mHeight) * 0.5f;
\t\tPvzpParticleSystem* aParticle = mApp->AddPvzpParticle(
\t\t\taPosX,
\t\t\taPosY,
\t\t\tmixedbag::runtime::BarrelLinkSpec::kBarrelRenderOrder,
\t\t\tstatic_cast<ParticleEffect>(mixedbag::runtime::BarrelLinkSpec::kBarrelExplodeParticleId)
\t\t);
\t\tOverrideParticleScale(aParticle);
#endif
\t}"""

    patch("src/Lawn/Zombie.cpp", old_die, new_die, "DieNoLoot ZOMBIE_BARREL destroy hook")

    zombie_text = (PORTABLE / "src/Lawn/Zombie.cpp").read_text(encoding="utf-8")
    assert "BarrelLinkSpec::kRollerPhase" in zombie_text
    assert "BarrelLinkSpec::kBarrelPhase" in zombie_text
    assert "BarrelLinkSpec::kBarrelFoleyExplode" in zombie_text
    print("OK: M4.6 BARREL/BARREL_ROLLER runtime hooks verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
