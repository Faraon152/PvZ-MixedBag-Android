#!/usr/bin/env python3
"""Wire verified mixedbag::runtime::ComputeHelmDamageStage() into
Zombie::GetHelmDamageIndex() for HELMTYPE_ICEBLOCK and HELMTYPE_BLACKFOOTBALL
in third_party/PvZ-Portable/src/Lawn/Zombie.cpp.

Must run after apply_m4_combat_hooks_patch.py (which adds MixedBagCombatLogic.h
and Transitively includes MixedBagRuntimeRules.h). Idempotent.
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

    old = """\tif (mHelmType == HelmType::HELMTYPE_BRICK)
\t{
\t\tif (mHelmMaxHealth <= 0) return 0;
\t\tif (static_cast<float>(mHelmHealth) / static_cast<float>(mHelmMaxHealth) < MixedBag::Brickhead::STAGE_2_REMAINING_FRACTION) return 2;
\t\tif (static_cast<float>(mHelmHealth) / static_cast<float>(mHelmMaxHealth) < MixedBag::Brickhead::STAGE_1_REMAINING_FRACTION) return 1;
\t\treturn 0;
\t}"""

    new = old + """
\tif (mHelmType == HelmType::HELMTYPE_ICEBLOCK || mHelmType == HelmType::HELMTYPE_BLACKFOOTBALL)
\t{
\t\treturn static_cast<int>(mixedbag::runtime::ComputeHelmDamageStage(mHelmHealth, mHelmMaxHealth));
\t}"""

    patch("src/Lawn/Zombie.cpp", old, new, "GetHelmDamageIndex ICEBLOCK/BLACKFOOTBALL")

    zombie_text = (PORTABLE / "src/Lawn/Zombie.cpp").read_text(encoding="utf-8")
    assert "ComputeHelmDamageStage(mHelmHealth, mHelmMaxHealth)" in zombie_text
    print("OK: GetHelmDamageIndex runtime hook verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
