#!/usr/bin/env python3
"""Compare Mixed Bag reanimation tracks and keyframes against vanilla XML."""
from __future__ import annotations

import argparse
import json
import math
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from compiled_to_xml import REANIM_DEF, decode, read_pak

VALUE_FIELDS = ("x", "y", "kx", "ky", "sx", "sy", "f", "a", "i", "font", "text")


def norm_value(value):
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"non-finite reanimation value: {value}")
        return round(value, 6)
    return value


def signature_from_compiled(definition):
    tracks = {}
    for track in definition["track"]:
        frames = []
        for frame in track["t"]:
            frames.append(tuple((field, norm_value(frame[field]))
                                for field in VALUE_FIELDS if frame[field] not in (None, "")))
        tracks[str(track["name"])] = frames
    return {"fps": norm_value(definition["fps"]), "tracks": tracks}


def signature_from_xml(raw):
    root = ET.fromstring(b"<root>" + raw + b"</root>")
    fps_text = root.findtext("fps", default="0")
    tracks = {}
    for track in root.findall("track"):
        name = track.findtext("name", default="")
        frames = []
        for frame in track.findall("t"):
            values = []
            for field in VALUE_FIELDS:
                node = frame.find(field)
                if node is None or node.text is None:
                    continue
                value = node.text
                if field in ("i", "font", "text"):
                    values.append((field, value))
                else:
                    values.append((field, norm_value(float(value))))
            frames.append(tuple(values))
        tracks[name] = frames
    return {"fps": norm_value(float(fps_text)), "tracks": tracks}


def signatures_from_pak(path: Path):
    result = {}
    for name, blob in read_pak(path).items():
        low = name.lower().replace("\\", "/")
        if low.startswith("compiled/reanim/") and low.endswith(".reanim.compiled"):
            _, definition = decode(blob, REANIM_DEF, name)
            rel = low[len("compiled/reanim/"):-len(".reanim.compiled")]
            result[rel] = signature_from_compiled(definition)
    return result


def signatures_from_fallback(path: Path):
    result = {}
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            low = name.lower().replace("\\", "/")
            if low.startswith("reanim/") and low.endswith(".reanim"):
                rel = low[len("reanim/"):-len(".reanim")]
                result[rel] = signature_from_xml(archive.read(name))
    return result


def compare_one(name, mixed, vanilla):
    mt, vt = mixed["tracks"], vanilla["tracks"]
    added, removed = sorted(set(mt) - set(vt)), sorted(set(vt) - set(mt))
    changed = []
    for track_name in sorted(set(mt) & set(vt)):
        mf, vf = mt[track_name], vt[track_name]
        if mf == vf:
            continue
        paired_count = min(len(mf), len(vf))
        changed_fields = set()
        changed_indices = []
        for index in range(paired_count):
            mvalues, vvalues = dict(mf[index]), dict(vf[index])
            frame_fields = set(mvalues) | set(vvalues)
            differences = {
                field for field in frame_fields
                if mvalues.get(field) != vvalues.get(field)
            }
            if differences:
                changed_indices.append(index)
                changed_fields.update(differences)
        # Include fields present only in added/removed tail keyframes.
        for frame in mf[paired_count:] + vf[paired_count:]:
            changed_fields.update(dict(frame))
        changed.append({
            "track": track_name,
            "mixedbag_keyframes": len(mf),
            "vanilla_keyframes": len(vf),
            "keyframe_count_changed": len(mf) != len(vf),
            "added_keyframes": max(0, len(mf) - len(vf)),
            "removed_keyframes": max(0, len(vf) - len(mf)),
            "changed_fields": sorted(changed_fields),
            "changed_keyframe_indices": changed_indices,
            "keyframes_changed": len(changed_indices),
        })
    return {
        "reanimation": name,
        "fps_changed": mixed["fps"] != vanilla["fps"],
        "mixedbag_fps": mixed["fps"],
        "vanilla_fps": vanilla["fps"],
        "added_tracks": added,
        "removed_tracks": removed,
        "changed_tracks": changed,
        "mixedbag_track_count": len(mt),
        "vanilla_track_count": len(vt),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mixedbag_pak", type=Path)
    ap.add_argument("vanilla_fallback_zip", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    mixed = signatures_from_pak(args.mixedbag_pak)
    vanilla = signatures_from_fallback(args.vanilla_fallback_zip)
    common = sorted(set(mixed) & set(vanilla))
    rows = []
    for name in common:
        row = compare_one(name, mixed[name], vanilla[name])
        if (row["fps_changed"] or row["added_tracks"] or row["removed_tracks"]
                or row["changed_tracks"]):
            rows.append(row)

    report = {
        "mixedbag_reanimations": len(mixed),
        "vanilla_reanimations": len(vanilla),
        "compared_reanimations": len(common),
        "mixedbag_only_reanimations": sorted(set(mixed) - set(vanilla)),
        "vanilla_only_reanimations": sorted(set(vanilla) - set(mixed)),
        "changed_reanimations": rows,
        "changed_reanimation_count": len(rows),
        "added_track_count": sum(len(x["added_tracks"]) for x in rows),
        "removed_track_count": sum(len(x["removed_tracks"]) for x in rows),
        "changed_track_count": sum(len(x["changed_tracks"]) for x in rows),
        "changed_keyframe_count": sum(
            item["keyframes_changed"] for row in rows for item in row["changed_tracks"]),
        "baseline": "vanilla XML entries from app/src/main/assets/source-fallback.zip",
        "comparison": "Track names, FPS, ordered keyframe values, and image/font/text fields; float values rounded to 6 decimals.",
        "limitations": [
            "Animation differences do not establish gameplay trigger conditions.",
            "Track visibility and timing still depend on the corresponding game code.",
            "A changed animation is not necessarily a changed gameplay mechanic."
        ]
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Reanimation audit: {len(mixed)} Mixed Bag, {len(vanilla)} vanilla, "
          f"{len(rows)} changed, {report['changed_track_count']} changed tracks, "
          f"{report['changed_keyframe_count']} changed keyframes")
    for row in rows:
        print(f"* {row['reanimation']}: +{len(row['added_tracks'])} "
              f"-{len(row['removed_tracks'])} ~{len(row['changed_tracks'])} tracks")


if __name__ == "__main__":
    main()
