#!/usr/bin/env python3
"""Compare Mixed Bag compiled reanimation tracks against vanilla XML fallback."""
from __future__ import annotations
import argparse, json, zipfile
from pathlib import Path
from compiled_to_xml import REANIM_DEF, decode, read_pak
import xml.etree.ElementTree as ET

def tracks_from_pak(path: Path) -> dict[str, set[str]]:
    pak = read_pak(path)
    result = {}
    for name, blob in pak.items():
        low = name.lower().replace("\\\\", "/")
        if low.startswith("compiled/reanim/") and low.endswith(".reanim.compiled"):
            _, definition = decode(blob, REANIM_DEF, name)
            rel = low[len("compiled/reanim/"):-len(".reanim.compiled")]
            result[rel] = {str(t["name"]) for t in definition["track"]}
    return result

def tracks_from_fallback(path: Path) -> dict[str, set[str]]:
    result = {}
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            low = name.lower().replace("\\\\", "/")
            if low.startswith("reanim/") and low.endswith(".reanim"):
                rel = low[len("reanim/"):-len(".reanim")]
                root = ET.fromstring(b"<root>" + archive.read(name) + b"</root>")
                result[rel] = {node.findtext("name", default="") for node in root.findall("track")}
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mixedbag_pak", type=Path)
    ap.add_argument("vanilla_fallback_zip", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    mixed = tracks_from_pak(args.mixedbag_pak)
    vanilla = tracks_from_fallback(args.vanilla_fallback_zip)
    rows = []
    for name in sorted(set(mixed) & set(vanilla)):
        added = sorted(mixed[name] - vanilla[name])
        removed = sorted(vanilla[name] - mixed[name])
        if added or removed:
            rows.append({"reanimation": name, "added_tracks": added, "removed_tracks": removed,
                         "mixedbag_track_count": len(mixed[name]), "vanilla_track_count": len(vanilla[name])})
    report = {
        "mixedbag_reanimations": len(mixed),
        "vanilla_reanimations": len(vanilla),
        "compared_reanimations": len(set(mixed) & set(vanilla)),
        "mixedbag_only_reanimations": sorted(set(mixed) - set(vanilla)),
        "vanilla_only_reanimations": sorted(set(vanilla) - set(mixed)),
        "changed_reanimations": rows,
        "changed_reanimation_count": len(rows),
        "new_track_count": sum(len(x["added_tracks"]) for x in rows),
        "removed_track_count": sum(len(x["removed_tracks"]) for x in rows),
        "baseline": "vanilla XML entries from app/src/main/assets/source-fallback.zip; ORIGINALS/main_original.pak is not a vanilla baseline",
        "note": "Track-name comparison only; it does not infer gameplay semantics or prove that every added track is visible."
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"Reanimation track audit: {len(mixed)} Mixed Bag, {len(vanilla)} vanilla, "
          f"{len(rows)} changed, {report['new_track_count']} added track names")
    for row in rows:
        print(f"* {row['reanimation']}: +{len(row['added_tracks'])} -{len(row['removed_tracks'])}")

if __name__ == "__main__":
    main()
