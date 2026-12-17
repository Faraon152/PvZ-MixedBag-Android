#!/usr/bin/env python3
"""Audit a PopCap PvZ PAK and its ResourceManifest without extracting game assets."""
from __future__ import annotations

import argparse
import struct
import sys
import zlib
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

XOR_KEY = 0xF7
PAK_MAGIC = 0xBAC04AC0
PAK_END_FLAG = 0x80
IMAGE_EXTENSIONS = (".png", ".jpg", ".gif", ".tga")
SOUND_EXTENSIONS = (".wav", ".mp3", ".ogg", ".au")


def decode(data: bytes) -> bytes:
    return bytes(value ^ XOR_KEY for value in data)


def parse_pak(path: Path) -> tuple[set[str], bytes]:
    raw = path.read_bytes()
    if len(raw) < 9:
        raise ValueError("PAK is too small; it may be a Git LFS pointer")
    offset = 0

    def take(count: int) -> bytes:
        nonlocal offset
        if count < 0 or offset + count > len(raw):
            raise ValueError("Truncated PAK directory")
        block = decode(raw[offset:offset + count])
        offset += count
        return block

    magic, version = struct.unpack("<II", take(8))
    if magic != PAK_MAGIC or version != 0:
        raise ValueError(f"Invalid PAK header: magic=0x{magic:08X}, version={version}")

    entries: list[tuple[str, int]] = []
    for _ in range(100_000):
        flags = take(1)[0]
        if flags & PAK_END_FLAG:
            break
        name_length = take(1)[0]
        if not 0 < name_length <= 255:
            raise ValueError(f"Invalid PAK entry name length: {name_length}")
        name = take(name_length).decode("utf-8", "replace")
        size = struct.unpack("<I", take(4))[0]
        take(8)  # timestamp
        entries.append((name, size))
    else:
        raise ValueError("PAK directory end marker not found")

    payload_start = offset
    total_payload = sum(size for _, size in entries)
    if payload_start + total_payload != len(raw):
        raise ValueError("PAK directory and payload lengths do not match")

    manifest = None
    compiled_count = 0
    compiled_errors: list[tuple[str, str]] = []
    payload_offset = payload_start
    file_names = set()
    for name, size in entries:
        normalized = name.replace("/", "\\\\").casefold()
        file_names.add(normalized)
        payload = raw[payload_offset:payload_offset + size]
        if normalized == "properties\\\\resources.xml":
            manifest = decode(payload)
        if normalized.startswith("compiled\\\\") and normalized.endswith(".compiled"):
            compiled_count += 1
            compiled = decode(payload)
            try:
                if len(compiled) < 8:
                    raise ValueError("header shorter than 8 bytes")
                cookie, expected_size = struct.unpack_from("<II", compiled, 0)
                if cookie != 0xDEADFED4:
                    raise ValueError(f"bad cookie 0x{cookie:08X}")
                decoded = zlib.decompress(compiled[8:])
                if len(decoded) != expected_size:
                    raise ValueError(f"decompressed size {len(decoded)} != header {expected_size}")
            except (ValueError, zlib.error, struct.error) as exc:
                compiled_errors.append((name, str(exc)))
        payload_offset += size

    if manifest is None:
        raise ValueError("properties/resources.xml is missing from PAK")
    if compiled_errors:
        details = "; ".join(f"{name}: {error}" for name, error in compiled_errors[:10])
        raise ValueError(f"{len(compiled_errors)} invalid compiled resources: {details}")
    if compiled_count == 0:
        raise ValueError("No compiled resources found in PAK")
    print(f"Compiled resources: {compiled_count} (cookie + zlib + size checks passed)")
    return file_names, manifest


def normalize_path(path: str) -> str:
    return path.replace("/", "\\").replace("\\\\", "\\").casefold()


def image_candidates(path: str) -> list[str]:
    slash = path.rfind("\\")
    dot = path.rfind(".")
    extension = path[dot:] if dot > slash else ""
    base = path[:dot] if extension else path
    exts = (extension,) if extension else IMAGE_EXTENSIONS
    candidates = [base + ext for ext in exts]

    # Match ImageLib::GetImage's alpha companion naming conventions.
    slash_end = slash + 1 if slash >= 0 else 0
    alpha_prefix = path[:slash_end] + "_" + path[slash_end:]
    alpha_suffix = path + "_"
    for alpha_path in (alpha_prefix, alpha_suffix):
        alpha_dot = alpha_path.rfind(".")
        alpha_slash = alpha_path.rfind("\\")
        alpha_ext = alpha_path[alpha_dot:] if alpha_dot > alpha_slash else ""
        alpha_base = alpha_path[:alpha_dot] if alpha_ext else alpha_path
        candidates.extend(
            alpha_base + ext for ext in ((alpha_ext,) if alpha_ext else IMAGE_EXTENSIONS)
        )
    return candidates


def audit(pak_path: Path) -> int:
    files, manifest = parse_pak(pak_path)
    root = ET.fromstring(manifest)
    if root.tag != "ResourceManifest":
        raise ValueError(f"Unexpected manifest root: {root.tag}")

    counts: Counter[str] = Counter()
    ids: set[tuple[str, str]] = set()
    duplicates = []
    missing = []
    groups = root.findall("Resources")

    for group in groups:
        group_id = group.attrib.get("id", "")
        default_path = ""
        default_prefix = ""
        for node in group:
            if node.tag == "SetDefaults":
                if "path" in node.attrib:
                    default_path = node.attrib["path"].rstrip("/\\")
                if "idprefix" in node.attrib:
                    default_prefix = node.attrib["idprefix"].rstrip("/\\")
                continue
            if node.tag not in ("Image", "Sound", "Font"):
                continue

            counts[node.tag] += 1
            raw_id = node.attrib.get("id", "")
            raw_path = node.attrib.get("path", "")
            if not raw_id or not raw_path:
                missing.append((node.tag, group_id, "missing id/path"))
                continue

            typed_id = (node.tag, default_prefix + raw_id)
            if typed_id in ids:
                duplicates.append((node.tag, typed_id[1], group_id))
            ids.add(typed_id)

            path = normalize_path((default_path + "/" if default_path else "") + raw_path)
            if node.tag == "Image":
                candidates = image_candidates(path)
            elif node.tag == "Sound":
                candidates = [path + ext for ext in SOUND_EXTENSIONS]
            else:
                candidates = [path]

            if not any(candidate in files for candidate in candidates):
                missing.append((node.tag, group_id, path))

    print(f"PAK: {pak_path} ({pak_path.stat().st_size:,} bytes)")
    print(f"Groups: {len(groups)}")
    print("Resources: " + ", ".join(
        f"{key}={counts[key]}" for key in ("Image", "Sound", "Font")
    ))
    print(f"Unique typed IDs: {len(ids)}")
    print(f"Duplicate typed IDs: {len(duplicates)}")
    print(f"Unresolved resource paths: {len(missing)}")

    for item in duplicates[:30]:
        print("DUPLICATE:", item)
    for item in missing[:50]:
        print("MISSING:", item)

    if duplicates or missing:
        return 1
    print("Resource path audit: PASS (all resources resolve using upstream lookup rules)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pak", type=Path, help="main.pak to inspect")
    args = parser.parse_args()
    try:
        return audit(args.pak)
    except (OSError, ValueError, ET.ParseError, struct.error) as exc:
        print(f"Resource audit failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
