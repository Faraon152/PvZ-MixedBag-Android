#!/usr/bin/env python3
"""Export a safe, text-only PAK resource manifest for compatibility analysis."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import xml.etree.ElementTree as ET
from audit_mixedbag_resources import (parse_pak, normalize_path, image_candidates, SOUND_EXTENSIONS, source_resource_references, IMAGE_RESOURCE_ALIASES)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pak", type=Path)
    ap.add_argument("--resources-cpp", type=Path, default=Path("third_party/PvZ-Portable/src/Resources.cpp"))
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    files, raw = parse_pak(args.pak)
    root = ET.fromstring(raw)
    entries = []
    ids = set()
    for group in root.findall("Resources"):
        group_id = group.attrib.get("id", "")
        default_path = ""
        prefix = ""
        for node in group:
            if node.tag == "SetDefaults":
                default_path = node.attrib.get("path", default_path).rstrip("/\\")
                prefix = node.attrib.get("idprefix", prefix)
                continue
            if node.tag not in ("Image", "Font", "Sound"):
                continue
            rid = prefix + node.attrib.get("id", "")
            path = normalize_path((default_path + "/" if default_path else "") + node.attrib.get("path", ""))
            if node.tag == "Image":
                candidates = image_candidates(path)
            elif node.tag == "Sound":
                candidates = [path + ext for ext in SOUND_EXTENSIONS]
            else:
                candidates = [path]
            resolved = next((p for p in candidates if p in files), None)
            entries.append({"group": group_id, "type": node.tag, "id": rid,
                            "path": path, "resolved_file": resolved})
            ids.add((node.tag, rid))
    refs = source_resource_references(args.resources_cpp)
    missing = []
    aliases = []
    unsupported = []
    for fn, values in refs.items():
        for kind, rid in values:
            if (kind, rid) in ids:
                continue
            alias = IMAGE_RESOURCE_ALIASES.get(rid) if kind == "Image" else None
            if alias is not None and ("Image", alias) in ids:
                aliases.append({"function": fn, "id": rid, "alias": alias})
            elif fn == "ExtractDelayLoad_ZombatarResources":
                unsupported.append({"function": fn, "type": kind, "id": rid})
            else:
                missing.append({"function": fn, "type": kind, "id": rid})
    report = {
        "format": 2,
        "pak": str(args.pak),
        "manifest_entries": len(entries),
        "source_missing_count": len(missing),
        "source_missing": missing,
        "source_alias_count": len(aliases),
        "source_aliases": aliases,
        "source_non_blocking_count": len(unsupported),
        "source_non_blocking": unsupported,
        "resources": entries,
        "relevant_image_files": sorted(p for p in files if p.startswith("images\\"))
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Exported {len(entries)} manifest entries; {len(aliases)} aliases, {len(unsupported)} unsupported, {len(missing)} unresolved IDs -> {args.output}")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
