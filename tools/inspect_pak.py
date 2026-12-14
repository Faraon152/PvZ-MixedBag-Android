#!/usr/bin/env python3
"""Validate/list a PvZ PAK archive (including its 0xF7 XOR byte transform)."""
import argparse
import json
import struct
from pathlib import Path

MAGIC = 0xBAC04AC0
XOR_KEY = 0xF7
END_FLAG = 0x80


def inspect(path: Path):
    raw = path.read_bytes()
    data = bytes(value ^ XOR_KEY for value in raw)
    if len(data) < 9:
        raise ValueError("file is too small")
    magic, version = struct.unpack_from("<II", data, 0)
    if magic != MAGIC or version != 0:
        raise ValueError(f"unsupported header: magic=0x{magic:08x}, version={version}")

    pos = 8
    entries = []
    payload_total = 0
    while pos < len(data):
        flags = data[pos]
        pos += 1
        if flags & END_FLAG:
            break
        if pos >= len(data):
            raise ValueError("truncated entry name length")
        name_len = data[pos]
        pos += 1
        if not name_len or name_len > 255 or pos + name_len + 12 > len(data):
            raise ValueError("invalid or truncated entry")
        name = data[pos:pos + name_len].decode("utf-8", "replace")
        pos += name_len
        size = struct.unpack_from("<I", data, pos)[0]
        pos += 4 + 8  # file size + FILETIME
        entries.append({"path": name, "size": size})
        payload_total += size
    else:
        raise ValueError("missing PAK end marker")

    data_start = pos
    if data_start + payload_total != len(data):
        raise ValueError(
            f"payload length mismatch: directory ends at {data_start}, "
            f"declared payload {payload_total}, file length {len(data)}"
        )
    return {
        "file": path.name,
        "file_size": len(raw),
        "magic": f"0x{magic:08X}",
        "version": version,
        "entry_count": len(entries),
        "directory_end_offset": data_start,
        "payload_bytes": payload_total,
        "payload_length_matches": True,
        "entries": entries,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pak", type=Path)
    parser.add_argument("--json", type=Path, help="write full manifest JSON")
    args = parser.parse_args()
    result = inspect(args.pak)
    print(f"PAK OK: {result['file']}")
    print(f"Size: {result['file_size']:,} bytes")
    print(f"Entries: {result['entry_count']:,}")
    print(f"Directory end: {result['directory_end_offset']:,}")
    print(f"Payload bytes: {result['payload_bytes']:,}")
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Manifest: {args.json}")


if __name__ == "__main__":
    main()
