#!/usr/bin/env python3
"""Verify extracted Mixed Bag 1.0.4 binary assets (reanim, particle XML, sounds)
against the verified asset manifest before packing them into main.pak.

Usage:
    python3 tools/stage5_pack_manifest.py <path-to-extracted-assets-dir>
"""

from __future__ import annotations

import sys
from pathlib import Path

REQUIRED_PARTICLES = [
    "particles/ZombieBrick.xml",
]

REQUIRED_SOUNDS = [
    "sounds/brickhit.ogg",
    "sounds/brickhit2.ogg",
    "sounds/icehit.ogg",
    "sounds/icehit2.ogg",
]

REQUIRED_REANIM_TAIL = [
    "reanim/Zombie_blackfootball.reanim",
    "reanim/Zombie_iceblock.reanim",
    "reanim/Zombie_scout.reanim",
    "reanim/Fire_attach.reanim",
    "reanim/Zombie_barrelroller.reanim",
    "reanim/Barrel.reanim",
    "reanim/Zombie_vimpire.reanim",
    "reanim/CandyPea.reanim",
]


def check_group(root: Path, label: str, rel_paths: list[str]) -> tuple[int, list[str]]:
    missing: list[str] = []
    present = 0
    for rel in rel_paths:
        candidate = root / rel
        if candidate.is_file():
            present += 1
            continue
        parent = candidate.parent
        target_lower = candidate.name.lower()
        if parent.is_dir() and any(f.name.lower() == target_lower for f in parent.iterdir()):
            present += 1
        else:
            missing.append(rel)
    print(f"[{label}] {present}/{len(rel_paths)} present")
    return present, missing


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python3 tools/stage5_pack_manifest.py <extracted-assets-dir>", file=sys.stderr)
        return 2
    root = Path(argv[1])
    if not root.is_dir():
        print(f"ERROR: directory not found: {root}", file=sys.stderr)
        return 1

    all_missing: list[str] = []
    for label, group in (
        ("particles", REQUIRED_PARTICLES),
        ("sounds", REQUIRED_SOUNDS),
        ("reanim", REQUIRED_REANIM_TAIL),
    ):
        _, missing = check_group(root, label, group)
        all_missing.extend(missing)

    if all_missing:
        print("\nMissing files:")
        for rel in all_missing:
            print(f"  - {rel}")
        return 1
    print("\nOK: All checked Stage 5 key assets are present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
  
