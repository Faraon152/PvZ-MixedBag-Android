#!/usr/bin/env python3
"""Add compile-time contract checks connecting gProjectileDefinition in
third_party/PvZ-Portable/src/Lawn/Projectile.cpp directly to
MixedBag/MixedBagProjectileDefs.h (25 entries, SPIKE = 30 damage).

Must run after apply_stage5_assets_patch.py and apply_stage6_projectile_defs_patch.py.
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

    patch(
        "src/Lawn/Projectile.cpp",
        '#include "Projectile.h"',
        '#include "Projectile.h"\n#include "MixedBag/MixedBagProjectileDefs.h"',
        "Include MixedBagProjectileDefs.h in Projectile.cpp",
    )

    patch(
        "src/Lawn/Projectile.cpp",
        """\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_24, .mImageRow = 0, .mDamage = 15 }
};""",
        """\t{ .mProjectileType = ProjectileType::PROJECTILE_MIXEDBAG_24, .mImageRow = 0, .mDamage = 15 }
};

static_assert(
\tstd::size(gProjectileDefinition) == static_cast<std::size_t>(mixedbag::projectiles::kProjectileDefsCount),
\t"gProjectileDefinition size must match Mixed Bag 1.0.4 (25)"
);
static_assert(
\tgProjectileDefinition[ProjectileType::PROJECTILE_SPIKE].mDamage == mixedbag::projectiles::kProjectileDefs[8].damage,
\t"PROJECTILE_SPIKE damage must match Mixed Bag 1.0.4 (30)"
);""",
        "ProjectileDefs compile-time static_assert contract",
    )

    projectile_text = (PORTABLE / "src/Lawn/Projectile.cpp").read_text(encoding="utf-8")
    assert '#include "MixedBag/MixedBagProjectileDefs.h"' in projectile_text
    assert "kProjectileDefsCount" in projectile_text
    print("OK: Projectile.cpp compile-time contract verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
  
