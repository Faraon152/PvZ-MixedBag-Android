#!/usr/bin/env python3
"""Extended offline contract validator covering ALL 6 Mixed Bag 1.0.4 tables
(gPlantDefs, gZombieDefs, gModifierDefs, gDeckDefs, gGadgetDefs, gPerkDefs),
sentinel rows, and unique active identifiers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

EXPECTED_EXE_SHA256 = (
    "3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9"
)

EXPECTED_COUNTS = {
    "gPlantDefs": 92,
    "gZombieDefs": 44,
    "gModifierDefs": 18,
    "gDeckDefs": 6,
    "gGadgetDefs": 9,
    "gPerkDefs": 15,
}

EXPECTED_MODIFIERS = [
    "MODIFIER_PORTALS", "MODIFIER_LITTLE_ZOMBIES", "MODIFIER_CONVEYOR",
    "MODIFIER_ADVENTURE_PLUS", "MODIFIER_GRAVE_DANGER", "MODIFIER_FOGGY",
    "MODIFIER_AMBUSH", "MODIFIER_RAINING_SEEDS", "MODIFIER_CLOUDY_DAY",
    "MODIFIER_INVISIGHOUL", "MODIFIER_BLOOD_MOON", "MODIFIER_HORDE",
    "MODIFIER_QUICK", "MODIFIER_SCARY_POTTER", "MODIFIER_GIGA_ZOMBIES",
    "MODIFIER_HEAL_MOON", "MODIFIER_BOOGIE_MOON", "MODIFIER_GIGA_MOON",
]

EXPECTED_DECKS = [
    "DEFAULT_DECK", "MUSHROOM_DECK", "STALLER_DECK", "ZOMBIE_DECK", "DEBUG_DECK",
]

EXPECTED_GADGETS = [
    "SHOVEL", "BUTTER", "LADDER", "GLOVE", "BOWLINGNUT", "SPRAY", "CHOCOLATE", "MALLET",
]

EXPECTED_PERKS = [
    "MORE_STARTING_SUN", "RAKE", "MOWERPAK", "MORE_SEED_SLOTS", "MORE_REWARDS",
    "SMALL_NIGHT_SUNS", "DOUBLE_SKY_SUN", "SLOW_START", "LONGER_EFFECT",
    "TRIAL_SEED", "STARTING_SEED", "EXTRA_SPACE", "HYPNO_ZOMBIES", "SWEET_TOOTH",
]


def find_defs_path() -> Path:
    for p in (
        Path("engine/mixedbag/data/mixedbag_defs.json"),
        Path(__file__).resolve().parent.parent / "engine/mixedbag/data/mixedbag_defs.json",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("Could not locate engine/mixedbag/data/mixedbag_defs.json")


def validate_all(defs_path: Path) -> list[str]:
    errors: list[str] = []
    data = json.loads(defs_path.read_text(encoding="utf-8"))
    if data.get("source_exe_sha256") != EXPECTED_EXE_SHA256:
        errors.append("source_exe_sha256 mismatch")

    tables = data.get("tables", {})
    for tname, count in EXPECTED_COUNTS.items():
        entries = tables.get(tname, {}).get("entries", [])
        if len(entries) != count:
            errors.append(f"{tname}: got {len(entries)}, expected {count}")

    mods = [e.get("mModifierName") for e in tables["gModifierDefs"]["entries"]]
    if mods != EXPECTED_MODIFIERS:
        errors.append(f"gModifierDefs names mismatch: {mods}")

    decks = [e.get("mDeckName") for e in tables["gDeckDefs"]["entries"]]
    if decks[:-1] != EXPECTED_DECKS or decks[-1] is not None:
        errors.append(f"gDeckDefs names/sentinel mismatch: {decks}")

    gadgets = [e.get("mGadgetName") for e in tables["gGadgetDefs"]["entries"]]
    if gadgets[:-1] != EXPECTED_GADGETS or gadgets[-1] is not None:
        errors.append(f"gGadgetDefs names/sentinel mismatch: {gadgets}")

    perks = [e.get("mPerkName") for e in tables["gPerkDefs"]["entries"]]
    if perks[:-1] != EXPECTED_PERKS or perks[-1] is not None:
        errors.append(f"gPerkDefs names/sentinel mismatch: {perks}")

    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else find_defs_path()
    errs = validate_all(path)
    if errs:
        for e in errs:
            print("FAIL:", e, file=sys.stderr)
        return 1
    print(
        f"OK: {path} — all 6 tables verified "
        f"(18 modifiers, 5+1 decks, 8+1 gadgets, 14+1 perks, 92 plants, 44 zombies)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
