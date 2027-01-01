#!/usr/bin/env python3
"""Wire SHIELDTYPE_TRASHCAN runtime shield hooks into third_party/PvZ-Portable/src/Lawn/Zombie.cpp:
1. Initialize mShieldMaxHealth alongside mShieldHealth for ZOMBIE_TRASHCAN.
2. Play FOLEY_SHIELD_HIT for SHIELDTYPE_TRASHCAN in TakeShieldDamage().
3. Call DetachShield() for SHIELDTYPE_TRASHCAN in DropShield().

Must run after apply_m4_trashcan_patch.py. Idempotent.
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

    # 1. Set mShieldMaxHealth so GetShieldDamageIndex() has a valid denominator.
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
\t\tmShieldMaxHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;
\t\tbreak;""",
        "ZombieInitialize TRASHCAN mShieldMaxHealth",
    )

    # 2. Play FOLEY_SHIELD_HIT when SHIELDTYPE_TRASHCAN absorbs a hit.
    patch(
        "src/Lawn/Zombie.cpp",
        "\t\tif (mShieldType == ShieldType::SHIELDTYPE_DOOR || mShieldType == ShieldType::SHIELDTYPE_LADDER)",
        "\t\tif (mShieldType == ShieldType::SHIELDTYPE_DOOR || mShieldType == ShieldType::SHIELDTYPE_LADDER || mShieldType == ShieldType::SHIELDTYPE_TRASHCAN)",
        "TakeShieldDamage TRASHCAN FOLEY_SHIELD_HIT",
    )

    # 3. Call DetachShield() when SHIELDTYPE_TRASHCAN breaks in DropShield().
    old_drop = """\telse if (mShieldType == ShieldType::SHIELDTYPE_LADDER)
\t{
\t\tDetachShield();
\t\tif (!TestBit(theDamageFlags, static_cast<int>(DamageFlags::DAMAGE_DOESNT_LEAVE_BODY)))
\t\t{
\t\t\tfloat aPosX = mPosX + 31.0f;
\t\t\tfloat aPosY = mPosY + 80.0f;
\t\t\tPvzpParticleSystem* aParticle = mApp->AddPvzpParticle(aPosX, aPosY, mRenderOrder + 1, ParticleEffect::PARTICLE_ZOMBIE_LADDER);
\t\t\tOverrideParticleScale(aParticle);
\t\t}
\t}"""

    new_drop = old_drop + """
\telse if (mShieldType == ShieldType::SHIELDTYPE_TRASHCAN)
\t{
\t\tDetachShield();
\t}"""

    patch("src/Lawn/Zombie.cpp", old_drop, new_drop, "DropShield TRASHCAN DetachShield")

    zombie_text = (PORTABLE / "src/Lawn/Zombie.cpp").read_text(encoding="utf-8")
    assert "mShieldMaxHealth = mixedbag::zombie_specs::TRASHCAN_SHIELD_HEALTH;" in zombie_text
    assert "mShieldType == ShieldType::SHIELDTYPE_TRASHCAN)" in zombie_text
    assert "else if (mShieldType == ShieldType::SHIELDTYPE_TRASHCAN)" in zombie_text
    print("OK: TRASHCAN shield runtime hooks verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
