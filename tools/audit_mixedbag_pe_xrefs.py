#!/usr/bin/env python3
"""Dependency-free PE32/i386 string cross-reference auditor for Mixed Bag EXEs.

This reports absolute pointer references into .rdata. A reference is a useful
navigation point, not proof that the containing function implements the string's
semantic feature. It intentionally does not claim to recover control flow.
"""
from pathlib import Path
import argparse
import json
import struct


def parse_pe(path):
    data = Path(path).read_bytes()
    if data[:2] != b"MZ":
        raise ValueError("not an MZ/PE file")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    machine, section_count = struct.unpack_from("<HH", data, pe + 4)
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    optional = pe + 24
    magic = struct.unpack_from("<H", data, optional)[0]
    if machine != 0x14C or magic != 0x10B:
        raise ValueError("expected PE32 i386")
    image_base = struct.unpack_from("<I", data, optional + 28)[0]
    section_start = optional + optional_size
    sections = []
    for index in range(section_count):
        offset = section_start + index * 40
        name = data[offset:offset + 8].split(b"\0")[0].decode("ascii", "replace")
        virtual_size, virtual_address, raw_size, raw_pointer = struct.unpack_from(
            "<IIII", data, offset + 8
        )
        sections.append({
            "name": name,
            "va": virtual_address,
            "vsize": virtual_size,
            "raw_size": raw_size,
            "raw_ptr": raw_pointer,
        })
    return data, image_base, sections


def find_references(data, image_base, sections, target_va):
    needle = struct.pack("<I", target_va)
    refs = []
    for section in sections:
        start = section["raw_ptr"]
        end = min(len(data), start + section["raw_size"])
        cursor = start
        while cursor < end:
            offset = data.find(needle, cursor, end)
            if offset < 0:
                break
            refs.append({
                "section": section["name"],
                "va": f"0x{image_base + section['va'] + offset - start:08X}",
                "file_offset": offset,
            })
            cursor = offset + 1
    return refs


def audit(exe_path, names):
    data, image_base, sections = parse_pe(exe_path)
    rdata = next((section for section in sections if section["name"] == ".rdata"), None)
    if rdata is None:
        raise ValueError("missing .rdata section")
    results = []
    for name in names:
        needle = name.encode("ascii")
        start = rdata["raw_ptr"]
        end = min(len(data), start + rdata["raw_size"])
        offset = data.find(needle, start, end)
        if offset < 0:
            results.append({"string": name, "found": False, "references": []})
            continue
        target_va = image_base + rdata["va"] + offset - start
        results.append({
            "string": name,
            "found": True,
            "string_va": f"0x{target_va:08X}",
            "string_file_offset": offset,
            "references": find_references(data, image_base, sections, target_va),
        })
    return {
        "exe": Path(exe_path).name,
        "image_base": f"0x{image_base:08X}",
        "sections": sections,
        "strings": results,
        "limitations": [
            "Only direct absolute 32-bit pointer references are reported.",
            "Indirect references, hashes, encoded names, and table-driven lookups are not resolved.",
            "A reference address is not necessarily a function entry point.",
            "String presence or reference does not prove complete gameplay behavior.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe")
    parser.add_argument("--strings", nargs="*", default=[
        "Quick Play", "MODIFIER_PORTALS", "gPlantDefs", "gZombieDefs",
        "gDeckDefs", "gGadgetDefs", "gPerkDefs", "gModifierDefs",
        "BRICKHEAD_ZOMBIE",
    ])
    parser.add_argument("--out", default="mixedbag-pe-xrefs.json")
    args = parser.parse_args()
    result = audit(args.exe, args.strings)
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    for item in result["strings"]:
        refs = ", ".join(ref["va"] for ref in item["references"]) or "no direct xref"
        print(f"{item['string']}: {item.get('string_va', 'not found')} -> {refs}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
