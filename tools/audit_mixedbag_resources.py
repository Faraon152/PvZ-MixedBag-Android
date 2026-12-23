#!/usr/bin/env python3
"""Audit a PopCap PvZ PAK and its ResourceManifest without extracting game assets."""
from __future__ import annotations

import argparse
import re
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
        normalized = name.replace("/", "\\").casefold()
        file_names.add(normalized)
        payload = raw[payload_offset:payload_offset + size]
        if normalized == "properties\\resources.xml":
            manifest = decode(payload)
        if normalized.startswith("compiled\\") and normalized.endswith(".compiled"):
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
    return path.replace("/", "\\").replace("\\", "\\").casefold()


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



def source_resource_references(source_path: Path) -> dict[str, list[tuple[str, str]]]:
    """Return Get*Throw IDs grouped by Extract*Resources function."""
    source = source_path.read_text(encoding="utf-8")
    pattern = re.compile(r"bool\s+Sexy::(Extract\w+Resources)\s*\([^)]*\)\s*\{")
    refs: dict[str, list[tuple[str, str]]] = {}
    for match in pattern.finditer(source):
        depth = 1
        pos = match.end()
        start = pos
        while pos < len(source) and depth:
            if source[pos] == "{":
                depth += 1
            elif source[pos] == "}":
                depth -= 1
            pos += 1
        if depth:
            raise ValueError(f"Unclosed function body: {match.group(1)}")
        body = source[start:pos - 1]
        refs[match.group(1)] = re.findall(
            r'Get(Image|Font|Sound)Throw\s*\(\s*"([^"]+)"\s*\)', body
        )
    return refs


IMAGE_RESOURCE_ALIASES: dict[str, str] = {
    "IMAGE_ACHEESEMENTS_BACK_HIGHLIGHT": "IMAGE_ACHIEVEMENT_BACK_GLOW",
    "IMAGE_ACHEESEMENTS_BEJEWELED": "IMAGE_ACHIEVEMENT_BEJEWELED",
    "IMAGE_ACHEESEMENTS_BOOKWORM": "IMAGE_ACHIEVEMENT_BOOKWORM",
    "IMAGE_ACHEESEMENTS_CHINA": "IMAGE_ACHIEVEMENT_TILE_CHINA",
    "IMAGE_ACHEESEMENTS_CHUZZLE": "IMAGE_ACHIEVEMENT_CHUZZLE",
    "IMAGE_ACHEESEMENTS_HOLE_TILE": "IMAGE_ACHIEVEMENT_TILE",
    "IMAGE_ACHEESEMENTS_ICONS": "IMAGE_ACHIEVEMENTS_PORTRAITS",
    "IMAGE_ACHEESEMENTS_MORE_BUTTON": "IMAGE_ACHIEVEMENT_MORE",
    "IMAGE_ACHEESEMENTS_MORE_BUTTON_HIGHLIGHT": "IMAGE_ACHIEVEMENT_MORE_HIGHLIGHT",
    "IMAGE_ACHEESEMENTS_MORE_ROCK": "IMAGE_ACHIEVEMENT_ROCK",
    "IMAGE_ACHEESEMENTS_PEGGLE": "IMAGE_ACHIEVEMENT_PEGGLE",
    "IMAGE_ACHEESEMENTS_PIPE": "IMAGE_ACHIEVEMENT_PIPE",
    "IMAGE_ACHEESEMENTS_TOP_BUTTON": "IMAGE_ACHIEVEMENT_TOP",
    "IMAGE_ACHEESEMENTS_TOP_BUTTON_HIGHLIGHT": "IMAGE_ACHIEVEMENT_TOP_HIGHLIGHT",
    "IMAGE_ACHEESEMENTS_ZUMA": "IMAGE_ACHIEVEMENT_ZUMA",
    "IMAGE_QUICKPLAY_BACK_BUTTON": "IMAGE_QUICKPLAY_LEFT_BUTTON",
    "IMAGE_QUICKPLAY_BACK_BUTTON_HIGHLIGHT": "IMAGE_QUICKPLAY_BACK_HIGHLIGHT",
    "IMAGE_QUICKPLAY_MINIGAMES_BUTTON": "IMAGE_QUICKPLAY_BUTTON",
    "IMAGE_QUICKPLAY_MINIGAMES_BUTTON_HIGHLIGHT": "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT",
    "IMAGE_QUICKPLAY_MINIGAMES_CLOUD": "IMAGE_CLOUD_FOREGROUND",
    "IMAGE_QUICKPLAY_PUZZLES_BUTTON": "IMAGE_QUICKPLAY_BUTTON",
    "IMAGE_QUICKPLAY_PUZZLES_BUTTON_HIGHLIGHT": "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT",
    "IMAGE_QUICKPLAY_PUZZLES_CLOUD": "IMAGE_CLOUD_FOREGROUND",
    "IMAGE_QUICKPLAY_SURVIVAL_BUTTON": "IMAGE_QUICKPLAY_BUTTON",
    "IMAGE_QUICKPLAY_SURVIVAL_BUTTON_HIGHLIGHT": "IMAGE_QUICKPLAY_BUTTON_HIGHLIGHT",
    "IMAGE_QUICKPLAY_SURVIVAL_CLOUD": "IMAGE_CLOUD_FOREGROUND",
    "IMAGE_SELECTORSCREEN_ACHIEVEMENTS_BG": "IMAGE_ACHIEVEMENT_SELECTOR_TILE",
    "IMAGE_SELECTORSCREEN_ACHIEVEMENTS_PEDESTAL": "IMAGE_ACHIEVEMENT_BUTTON",
    "IMAGE_SELECTORSCREEN_ACHIEVEMENTS_PEDESTAL_PRESS": "IMAGE_ACHIEVEMENT_HIGHLIGHT",
    "IMAGE_SELECTORSCREEN_MOREWAYSTOPLAY_BG": "IMAGE_QUICKPLAY_BACKGROUND",
}


def audit_source_ids(root: ET.Element, source_path: Path) -> bool:
    """Compare source IDs with manifest IDs, accounting for verified aliases."""
    non_blocking_groups = {"ExtractDelayLoad_ZombatarResources"}
    manifest_ids: set[tuple[str, str]] = set()
    for group in root.findall("Resources"):
        prefix = ""
        for node in group:
            if node.tag == "SetDefaults":
                prefix = node.attrib.get("idprefix", prefix)
            elif node.tag in ("Image", "Font", "Sound") and node.attrib.get("id"):
                manifest_ids.add((node.tag, prefix + node.attrib["id"]))

    refs = source_resource_references(source_path)
    total = sum(len(items) for items in refs.values())
    missing_by_group: dict[str, list[tuple[str, str]]] = {}
    alias_count = 0
    invalid_aliases: list[tuple[str, str]] = []
    for function, items in refs.items():
        missing = []
        for kind, resource_id in items:
            if (kind, resource_id) in manifest_ids:
                continue
            alias = IMAGE_RESOURCE_ALIASES.get(resource_id) if kind == "Image" else None
            if alias is not None and ("Image", alias) in manifest_ids:
                alias_count += 1
                continue
            if alias is not None:
                invalid_aliases.append((resource_id, alias))
            missing.append((kind, resource_id))
        if missing:
            missing_by_group[function] = missing

    print(f"Upstream source: {source_path}")
    print(f"Get*Throw references: {total} across {len(refs)} extraction groups")
    print(f"Verified runtime image aliases: {alias_count}")
    if invalid_aliases:
        for source_id, target_id in invalid_aliases:
            print(f"INVALID IMAGE ALIAS: {source_id} -> {target_id} (target missing from PAK manifest)")
    print(f"Missing typed resource IDs after aliases: {sum(map(len, missing_by_group.values()))}")
    blocking_missing = {
        function: missing
        for function, missing in missing_by_group.items()
        if function not in non_blocking_groups
    }
    for function, missing in missing_by_group.items():
        status = "NON-BLOCKING (unsupported feature)" if function in non_blocking_groups else "BLOCKING"
        print(f"=== {function} ({len(missing)} missing; {status}) ===")
        for kind, resource_id in missing:
            print(f"  {kind}:{resource_id}")
    if blocking_missing or invalid_aliases:
        return False
    if missing_by_group:
        print("Source ID audit: PASS (aliases verified; unsupported groups excluded)")
    else:
        print("Source ID audit: PASS (all Get*Throw IDs exist or have verified aliases)")
    return True


def audit(pak_path: Path, source_path: Path) -> int:
    files, manifest = parse_pak(pak_path)
    root = ET.fromstring(manifest)
    if root.tag != "ResourceManifest":
        raise ValueError(f"Unexpected manifest root: {root.tag}")
    source_ids_ok = audit_source_ids(root, source_path)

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

    if duplicates or missing or not source_ids_ok:
        return 1
    print("Resource path audit: PASS (all resources resolve using upstream lookup rules)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pak", type=Path, help="main.pak to inspect")
    parser.add_argument("--resources-cpp", type=Path, default=Path("third_party/PvZ-Portable/src/Resources.cpp"), help="upstream Resources.cpp to compare against the PAK manifest")
    args = parser.parse_args()
    try:
        if not args.resources_cpp.is_file():
            raise ValueError(f"Upstream Resources.cpp not found: {args.resources_cpp}")
        return audit(args.pak, args.resources_cpp)
    except (OSError, ValueError, ET.ParseError, struct.error) as exc:
        print(f"Resource audit failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
