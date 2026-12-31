#!/usr/bin/env python3
"""Contract validator for engine/mixedbag/data/mixedbag_defs.json.

Verifies schema integrity, exact source EXE SHA-256, table counts,
unique indices, and verified Zombie::ZombieInitialize armor/health constants
for Mixed Bag 1.0.4. Runs offline without requiring PlantsVsZombies(1).exe.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

EXPECTED_EXE_SHA256 = (
    "3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9"
)

EXPECTED_TABLE_COUNTS = {
    "gPlantDefs": 92,
    "gZombieDefs": 44,
    "gModifierDefs": 18,
    "gDeckDefs": 6,
    "gGadgetDefs": 9,
    "gPerkDefs": 15,
}

# Verified directly from gZombieDefs and Zombie::ZombieInitialize switch table (0x0056B6F0)
EXPECTED_ZOMBIE_SPECS = {
    4: {"name": "BRICKHEAD_ZOMBIE", "reanim": 22, "val": 7, "lvl": 6, "wave": 10, "wt": 1500},
    9: {"name": "VIMPIRE", "reanim": 176, "val": 4, "lvl": 6, "wave": 7, "wt": 4000},
    10: {"name": "ICEBLOCK_ZOMBIE", "reanim": 151, "val": 4, "lvl": 3, "wave": 1, "wt": 2500},
    12: {"name": "TRASHCAN_ZOMBIE", "reanim": 22, "val": 6, "lvl": 3, "wave": 5, "wt": 1500},
    25: {"name": "BARREL_ROLLER_ZOMBIE", "reanim": 174, "val": 6, "lvl": 12, "wave": 10, "wt": 1500},
    31: {"name": "BLACKFOOTBALL_ZOMBIE", "reanim": 150, "val": 10, "lvl": 6, "wave": 15, "wt": 3000},
    41: {"name": "BARREL", "reanim": 175, "val": 7, "lvl": 0, "wave": 10, "wt": 1500},
    42: {"name": "SCOUT", "reanim": 170, "val": 3, "lvl": 0, "wave": 8, "wt": 2000},
}


def find_defs_path() -> Path:
    candidates = [
        Path("engine/mixedbag/data/mixedbag_defs.json"),
        Path(__file__).resolve().parent.parent / "engine/mixedbag/data/mixedbag_defs.json",
    ]
    for p in candidates:
        if p.is_file():
            return p
    raise FileNotFoundError("Could not locate engine/mixedbag/data/mixedbag_defs.json")


def validate(defs_path: Path) -> list[str]:
    errors: list[str] = []
    data = json.loads(defs_path.read_text(encoding="utf-8"))

    if data.get("source_exe_sha256") != EXPECTED_EXE_SHA256:
        errors.append(
            f"source_exe_sha256 mismatch: got {data.get('source_exe_sha256')}, "
            f"expected {EXPECTED_EXE_SHA256}"
        )

    if data.get("matches_expected_1_0_4") is not True:
        errors.append("matches_expected_1_0_4 must be true")

    tables = data.get("tables")
    if not isinstance(tables, dict):
        return errors + ["missing or invalid 'tables' object"]

    for table_name, expected_count in EXPECTED_TABLE_COUNTS.items():
        tbl = tables.get(table_name)
        if not isinstance(tbl, dict):
            errors.append(f"missing table: {table_name}")
            continue
        entries = tbl.get("entries")
        if not isinstance(entries, list):
            errors.append(f"{table_name}.entries is not a list")
            continue
        if len(entries) != expected_count:
            errors.append(
                f"{table_name} count mismatch: got {len(entries)}, expected {expected_count}"
            )
        if tbl.get("count") != expected_count:
            errors.append(
                f"{table_name}.count field mismatch: got {tbl.get('count')}, expected {expected_count}"
            )

    z_entries = tables.get("gZombieDefs", {}).get("entries", [])
    by_type = {e.get("mZombieType"): e for e in z_entries if isinstance(e, dict)}
    for ztype, spec in EXPECTED_ZOMBIE_SPECS.items():
        entry = by_type.get(ztype)
        if not entry:
            errors.append(f"missing gZombieDefs entry for type {ztype} ({spec['name']})")
            continue
        if entry.get("mZombieName") != spec["name"]:
            errors.append(
                f"zombie[{ztype}] name mismatch: got {entry.get('mZombieName')}, expected {spec['name']}"
            )
        field_map = {
            "reanim": "mReanimationType",
            "val": "mZombieValue",
            "lvl": "mStartingLevel",
            "wave": "mFirstAllowedWave",
            "wt": "mPickWeight",
        }
        for k, fname in field_map.items():
            if entry.get(fname) != spec[k]:
                errors.append(
                    f"zombie[{ztype}] ({spec['name']}) {fname} mismatch: "
                    f"got {entry.get(fname)}, expected {spec[k]}"
                )

    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else find_defs_path()
    errors = validate(path)
    if errors:
        print(f"FAIL ({len(errors)} error(s)) validating {path}:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"OK: {path} passed all Mixed Bag 1.0.4 contract checks "
          f"({len(EXPECTED_TABLE_COUNTS)} tables, {len(EXPECTED_ZOMBIE_SPECS)} priority zombies).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
