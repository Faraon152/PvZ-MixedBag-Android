#!/usr/bin/env python3
"""PE32 analyzer & x86->C AOT lifter skeleton for PlantsVsZombies_patched.exe.

Modes:
  --dry-run-pe <exe>            Parse PE32, sections, relocs, IAT map (no capstone needed).
  --lift <exe> --out <dir>      Disassemble reachable functions via capstone and emit C stubs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path


def parse_pe32(data: bytes) -> dict:
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe_off:pe_off + 4] != b"PE\x00\x00":
        raise ValueError("Invalid PE signature")
    machine, num_sections, _, _, _, opt_size, _ = struct.unpack_from("<HHIIIHH", data, pe_off + 4)
    opt_off = pe_off + 24
    magic = struct.unpack_from("<H", data, opt_off)[0]
    if magic != 0x010B:
        raise ValueError(f"Expected PE32 (0x010B), got 0x{magic:04x}")
    entry_rva = struct.unpack_from("<I", data, opt_off + 16)[0]
    image_base = struct.unpack_from("<I", data, opt_off + 28)[0]
    size_of_image = struct.unpack_from("<I", data, opt_off + 56)[0]

    sections = []
    sec_off = opt_off + opt_size
    for i in range(num_sections):
        off = sec_off + i * 40
        name = data[off:off + 8].rstrip(b"\x00").decode("ascii", errors="replace")
        vsize, va, rsize, rptr, _, _, _, _, flags = struct.unpack_from("<IIIIIIII I", data, off + 8)
        sections.append({
            "name": name,
            "rva": va,
            "va": image_base + va,
            "vsize": vsize,
            "raw_off": rptr,
            "raw_size": rsize,
            "flags": flags,
        })

    def rva_to_off(rva: int) -> int | None:
        for s in sections:
            if s["rva"] <= rva < s["rva"] + max(s["vsize"], s["raw_size"]):
                return s["raw_off"] + (rva - s["rva"])
        return None

    def read_cstr(off: int) -> str:
        end = data.find(b"\x00", off)
        return data[off:end].decode("ascii", errors="replace")

    imp_rva, _ = struct.unpack_from("<II", data, opt_off + 96 + 8)
    iat_map: list[dict] = []
    if imp_rva:
        cur = rva_to_off(imp_rva)
        while cur is not None:
            ilt, ts, fwd, name_rva, iat_rva = struct.unpack_from("<IIIII", data, cur)
            if not (ilt or ts or fwd or name_rva or iat_rva):
                break
            dll = read_cstr(rva_to_off(name_rva))
            t_off = rva_to_off(ilt if ilt else iat_rva)
            slot = 0
            while t_off is not None:
                val = struct.unpack_from("<I", data, t_off)[0]
                if val == 0:
                    break
                if val & 0x80000000:
                    sym = f"ORD#{val & 0xFFFF}"
                else:
                    sym = read_cstr(rva_to_off(val) + 2)
                iat_map.append({
                    "iat_va": image_base + iat_rva + slot * 4,
                    "dll": dll,
                    "symbol": sym,
                })
                slot += 1
                t_off += 4
            cur += 20

    reloc_rva, reloc_size = struct.unpack_from("<II", data, opt_off + 96 + 5 * 8)
    reloc_count = 0
    if reloc_rva and reloc_size:
        pos = rva_to_off(reloc_rva)
        end = pos + reloc_size
        while pos + 8 <= end:
            page_rva, blk_size = struct.unpack_from("<II", data, pos)
            if blk_size < 8:
                break
            n = (blk_size - 8) // 2
            for j in range(n):
                entry = struct.unpack_from("<H", data, pos + 8 + j * 2)[0]
                if (entry >> 12) == 3:
                    reloc_count += 1
            pos += blk_size

    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "machine": machine,
        "image_base": image_base,
        "entry_va": image_base + entry_rva,
        "size_of_image": size_of_image,
        "sections": sections,
        "iat_count": len(iat_map),
        "iat_map": iat_map,
        "reloc_highlow_count": reloc_count,
    }


def lift_with_capstone(data: bytes, pe: dict, out_dir: Path, max_funcs: int) -> int:
    try:
        from capstone import CS_ARCH_X86, CS_MODE_32, Cs
    except ImportError:
        print("ERROR: capstone is required for --lift mode (pip install capstone)", file=sys.stderr)
        return 2

    text_sec = next(s for s in pe["sections"] if s["name"] == ".text")
    text_va = text_sec["va"]
    text_end = text_va + text_sec["vsize"]
    text_bytes = data[text_sec["raw_off"]:text_sec["raw_off"] + text_sec["raw_size"]]

    md = Cs(CS_ARCH_X86, CS_MODE_32)
    queue = [pe["entry_va"]]
    seen: set[int] = set()
    emitted: list[tuple[int, int]] = []

    while queue and len(emitted) < max_funcs:
        fn_va = queue.pop(0)
        if fn_va in seen or not (text_va <= fn_va < text_end):
            continue
        seen.add(fn_va)
        off = fn_va - text_va
        insn_count = 0
        for insn in md.disasm(text_bytes[off:off + 4096], fn_va):
            insn_count += 1
            if insn.mnemonic == "call" and insn.op_str.startswith("0x"):
                try:
                    tgt = int(insn.op_str, 16)
                    if text_va <= tgt < text_end and tgt not in seen:
                        queue.append(tgt)
                except ValueError:
                    pass
            if insn.mnemonic in ("ret", "retn"):
                break
        emitted.append((fn_va, insn_count))

    out_dir.mkdir(parents=True, exist_ok=True)
    header = out_dir / "recomp_funcs.h"
    source = out_dir / "recomp_funcs.c"
    h_lines = ["#pragma once", '#include "recomp_runtime.h"', ""]
    c_lines = ['#include "recomp_funcs.h"', ""]
    for fn_va, insn_count in emitted:
        h_lines.append(f"void fn_{fn_va:08x}(RecompCtx* ctx); /* {insn_count} insns */")
        c_lines.append(f"void fn_{fn_va:08x}(RecompCtx* ctx) {{ (void)ctx; /* TODO lift {insn_count} insns */ }}")
    header.write_text("\n".join(h_lines) + "\n", encoding="utf-8")
    source.write_text("\n".join(c_lines) + "\n", encoding="utf-8")
    print(f"LIFTED skeleton: {len(emitted)} reachable functions -> {out_dir}")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run-pe", metavar="EXE")
    group.add_argument("--lift", metavar="EXE")
    parser.add_argument("--out", metavar="DIR", default="recomp/gen")
    parser.add_argument("--max-funcs", type=int, default=2000)
    args = parser.parse_args(argv)

    exe_path = Path(args.dry_run_pe or args.lift)
    if not exe_path.is_file():
        print(f"ERROR: EXE not found: {exe_path}", file=sys.stderr)
        return 1
    data = exe_path.read_bytes()
    pe = parse_pe32(data)
    if args.dry_run_pe:
        summary = {
            "sha256": pe["sha256"],
            "image_base": f"0x{pe['image_base']:08x}",
            "entry_va": f"0x{pe['entry_va']:08x}",
            "iat_count": pe["iat_count"],
            "reloc_highlow_count": pe["reloc_highlow_count"],
            "sections": len(pe["sections"]),
        }
        print(json.dumps(summary, indent=2))
        return 0
    return lift_with_capstone(data, pe, Path(args.out), args.max_funcs)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
