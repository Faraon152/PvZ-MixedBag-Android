#!/usr/bin/env python3
"""Sync all verified Mixed Bag 1.0.4 C++17 Stage 5/6 headers into
third_party/PvZ-Portable/src/MixedBag/ idempotently.

This does NOT modify asset loading paths or package an APK; it makes the
verified EXE tables (particles 11/109..120, reanims 143..188, projectiles
0..24, modifiers/decks/gadgets/perks, and runtime rules) directly available to
PvZ-Portable C++ translation units under "MixedBag/*.h".
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE = ROOT / "engine" / "mixedbag"
PORTABLE = ROOT / "third_party" / "PvZ-Portable"

HEADERS = (
    "MixedBagZombieSpecs.h",
    "MixedBagSystemsSpecs.h",
    "MixedBagStage5Assets.h",
    "MixedBagProjectileDefs.h",
    "MixedBagRuntimeRules.h",
    "MixedBagCombatLogic.h",
)


def main() -> int:
    if not PORTABLE.is_dir():
        print(f"ERROR: engine directory not found: {PORTABLE}", file=sys.stderr)
        return 1

    dst_dir = PORTABLE / "src" / "MixedBag"
    dst_dir.mkdir(parents=True, exist_ok=True)

    for name in HEADERS:
        src = ENGINE / name
        if not src.is_file():
            print(f"ERROR: missing source header: {src}", file=sys.stderr)
            return 1
        dst = dst_dir / name
        if dst.is_file() and dst.read_bytes() == src.read_bytes():
            print(f"SKIP (already synced): src/MixedBag/{name}")
        else:
            shutil.copy2(src, dst)
            print(f"SYNCED: src/MixedBag/{name}")

    print(f"OK: {len(HEADERS)} Mixed Bag headers synced into src/MixedBag/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
