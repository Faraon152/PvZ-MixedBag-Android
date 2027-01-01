#!/usr/bin/env python3
"""Wire verified Mixed Bag 1.0.4 combat headers and DropHelm hook for
HELMTYPE_BLACKFOOTBALL into third_party/PvZ-Portable/src/Lawn/Zombie.cpp
after apply_m4_5_6_patch.py and apply_stage5_assets_patch.py have run.

Idempotent: safe to run twice in a row. Does not package an APK.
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

    # 1. Include MixedBagCombatLogic.h inside Zombie.cpp (brings in RuntimeRules, ProjectileDefs, SystemsSpecs)
    patch(
        "src/Lawn/Zombie.cpp",
        '#include "MixedBag/MixedBagZombieSpecs.h"',
        '#include "MixedBag/MixedBagZombieSpecs.h"\n#include "MixedBag/MixedBagCombatLogic.h"',
        "Include MixedBagCombatLogic.h",
    )

    # 2. Wire DropHelm branch for HELMTYPE_BLACKFOOTBALL right after HELMTYPE_ICEBLOCK
    patch(
        "src/Lawn/Zombie.cpp",
        """\telse if (mHelmType == HelmType::HELMTYPE_ICEBLOCK)
\t{
\t\tGetTrackPosition("anim_ice", aPosX, aPosY);
\t\tReanimShowPrefix("anim_ice", RENDER_GROUP_HIDDEN);
\t}""",
        """\telse if (mHelmType == HelmType::HELMTYPE_ICEBLOCK)
\t{
\t\tGetTrackPosition("anim_ice", aPosX, aPosY);
\t\tReanimShowPrefix("anim_ice", RENDER_GROUP_HIDDEN);
\t}
\telse if (mHelmType == HelmType::HELMTYPE_BLACKFOOTBALL)
\t{
\t\tReanimShowPrefix("anim_hair", RENDER_GROUP_NORMAL);
\t}""",
        "DropHelm HELMTYPE_BLACKFOOTBALL",
    )

    # 3. Verify both hooks are present
    zombie_text = (PORTABLE / "src/Lawn/Zombie.cpp").read_text(encoding="utf-8")
    assert '#include "MixedBag/MixedBagCombatLogic.h"' in zombie_text
    assert "HelmType::HELMTYPE_BLACKFOOTBALL" in zombie_text
    print("OK: M4 combat hooks verified in Zombie.cpp.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
