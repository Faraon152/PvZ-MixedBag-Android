#!/usr/bin/env python3
"""Validate Mixed Bag Brickhead resources are assigned to their required load groups."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from compiled_to_xml import read_pak

pak_path = Path("app/src/main/assets/main.pak")
pak = read_pak(pak_path)
raw = pak.get("properties/resources.xml")
if raw is None:
    raise SystemExit("PAK is missing properties/resources.xml")

root = ET.fromstring(raw)
groups = {}
for group in root.findall("Resources"):
    group_id = group.attrib.get("id", "")
    ids = set()
    prefix = ""
    for node in group:
        if node.tag == "SetDefaults":
            prefix = node.attrib.get("idprefix", "")
        elif node.tag in ("Image", "Sound", "Font") and "id" in node.attrib:
            ids.add(prefix + node.attrib["id"])
    groups.setdefault(group_id, set()).update(ids)

required = {
    "LoadingImages": {
        "IMAGE_REANIM_ZOMBIE_BRICK1",
        "IMAGE_REANIM_ZOMBIE_BRICK2",
        "IMAGE_REANIM_ZOMBIE_BRICK3",
    },
    "LoadingSounds": {
        "SOUND_BRICKHIT",
        "SOUND_BRICKHIT2",
    },
}
failed = False
for group_id, expected in required.items():
    present = groups.get(group_id, set())
    missing = sorted(expected - present)
    print(f"{group_id}: found {len(expected) - len(missing)}/{len(expected)} required Brickhead resources")
    if missing:
        print("  MISSING: " + ", ".join(missing))
        failed = True
if failed:
    raise SystemExit("Brickhead resources are not assigned to the required preload groups")
print("Brickhead resources group validation: PASS")
