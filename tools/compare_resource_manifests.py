#!/usr/bin/env python3
"""Compare the decompilation's resources.xml with Mixed Bag's PAK manifest."""
import argparse
import json
import struct
import xml.etree.ElementTree as ET
from pathlib import Path


def decode_pak_resource(pak_path: Path, wanted: str) -> bytes:
    data = bytes(byte ^ 0xF7 for byte in pak_path.read_bytes())
    if struct.unpack_from('<II', data, 0) != (0xBAC04AC0, 0):
        raise ValueError('unsupported PAK header')
    pos = 8
    entries = []
    while True:
        flags = data[pos]
        pos += 1
        if flags & 0x80:
            break
        name_len = data[pos]
        pos += 1
        name = data[pos:pos + name_len].decode('utf-8', 'replace')
        pos += name_len
        size = struct.unpack_from('<I', data, pos)[0]
        pos += 12
        entries.append((name, size))
    offset = pos
    for name, size in entries:
        if name.replace('/', '\\').lower() == wanted.replace('/', '\\').lower():
            return data[offset:offset + size]
        offset += size
    raise FileNotFoundError(wanted)


def resource_ids(blob: bytes):
    root = ET.fromstring(blob)
    return {element.attrib['id'] for element in root.iter() if 'id' in element.attrib}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('base_xml', type=Path)
    ap.add_argument('mod_pak', type=Path)
    ap.add_argument('--json', type=Path)
    args = ap.parse_args()
    base = resource_ids(args.base_xml.read_bytes())
    mod = resource_ids(decode_pak_resource(args.mod_pak, 'properties\\resources.xml'))
    result = {
        'base_unique_ids': len(base),
        'mod_unique_ids': len(mod),
        'mod_only_ids': sorted(mod - base),
        'base_only_ids': sorted(base - mod),
    }
    print(f"Base unique IDs: {len(base)}")
    print(f"Mixed Bag unique IDs: {len(mod)}")
    print(f"IDs added by Mixed Bag resource manifest: {len(mod - base)}")
    print(f"Base IDs absent from Mixed Bag manifest: {len(base - mod)}")
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f"Diff written to: {args.json}")

if __name__ == '__main__':
    main()
