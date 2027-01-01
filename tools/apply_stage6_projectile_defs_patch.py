#!/usr/bin/env python3
"""Extend ProjectileType and gProjectileDefinition in third_party/PvZ-Portable
with Mixed Bag 1.0.4 values verified against gProjectileDefs[25] @ 0x00BEB440:
- Updates PROJECTILE_SPIKE (8) damage from 20 -> 30.
- Appends custom projectile types PROJECTILE_MIXEDBAG_14..24 with exact
  mImageRow and mDamage from engine/mixedbag/MixedBagProjectileDefs.h.
- Updates NUM_PROJECTILES from 14 -> 25.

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

    old_enum = """\tPROJECTILE_ZOMBIE_PEA = 13,
\tNUM_PROJECTILES = 14
};"""

    new_enum = """\tPROJECTILE_ZOMBIE_PEA = 13,
\tPROJECTILE_MIXEDBAG_14 = 14,
\tPROJECTILE_MIXEDBAG_15 = 15,
\tPROJECTILE_MIXEDBAG_16 = 16,
\tPROJECTILE_MIXEDBAG_17 = 17,
\tPROJECTILE_MIXEDBAG_18 = 18,
\tPROJECTILE_MIXEDBAG_19 = 19,
\tPROJECTILE_MIXEDBAG_20 = 20,
\tPROJECTILE_MIXEDBAG_21 = 21,
\tPROJECTILE_MIXEDBAG_22 = 22,
\tPROJECTILE_MIXEDBAG_23 = 23,
\tPROJECTILE_MIXEDBAG_24 = 24,
\tNUM_PROJECTILES = 25
};"""

    old_spike = """\t{ .mProjectileType = ProjectileType::PROJECTILE_SPIKE, .mImageRow = 0, .mDamage = 20 },"""
    new_spike = """\t{ .mProjectileType = ProjectileType::PROJECTILE_SPIKE, .mImageRow = 0, .mDamage = 30 },"""

    old_defs_tail = """\t{ .mProjectileType = ProjectileType::PROJECTILE_ZOMBIE_PEA, .mImageRow = 0, .mDamage = 20 }
};"""

    new_defs_tail = """\t{ .mProjectileType = ProjectileType::PROJECTILE_ZOMBIE_PEA, .mImageRow = 0, .mDamage = 20 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_14, .mImageRow = 0, .mDamage = 30 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_15, .mImageRow = 0, .mDamage = 15 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_16, .mImageRow = 0, .mDamage = 20 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_17, .mImageRow = 0, .mDamage = 40 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_18, .mImageRow = 0, .mDamage = 120 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_19, .mImageRow = 0, .mDamage = 10 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_20, .mImageRow = 0, .mDamage = 5 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_21, .mImageRow = 0, .mDamage = 30 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_22, .mImageRow = 0, .mDamage = 60 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_23, .mImageRow = 0, .mDamage = 30 },
\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_24, .mImageRow = 0, .mDamage = 15 }
};"""

    patch("src/ConstEnums.h", old_enum, new_enum, "ProjectileType MIXEDBAG_14..24")
    patch("src/Lawn/Projectile.cpp", old_spike, new_spike, "PROJECTILE_SPIKE damage 20->30")
    patch("src/Lawn/Projectile.cpp", old_defs_tail, new_defs_tail, "gProjectileDefinition MIXEDBAG_14..24")

    const_enums = (PORTABLE / "src/ConstEnums.h").read_text(encoding="utf-8")
    projectile_cpp = (PORTABLE / "src/Lawn/Projectile.cpp").read_text(encoding="utf-8")
    assert "NUM_PROJECTILES = 25" in const_enums
    assert "PROJECTILE_MIXEDBAG_24" in projectile_cpp
    assert "PROJECTILE_SPIKE, .mImageRow = 0, .mDamage = 30" in projectile_cpp
    print("OK: ProjectileType and gProjectileDefinition (25 entries) verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
