#!/usr/bin/env python3
"""PE32 analyzer & x86->C AOT lifter (v3) for PlantsVsZombies_patched.exe.

Modes:
  --dry-run-pe <exe>            Parse PE32, sections, relocs, IAT map (no capstone needed).
  --discover-fns <exe> --out    Scan .text + .reloc + direct call targets -> recomp_fn_map.json (no capstone).
  --emit-iat-only <exe> --out   Emit recomp_iat_table.c registering all IAT slots (no capstone).
  --lift <exe> --out <dir>      Seed from discovered functions, disassemble via capstone, emit lifted C11
                                via recomp_codegen.emit_function(), plus recomp_register_all_fns() and IAT table.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

from recomp_codegen import emit_function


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
    reloc_vas: list[int] = []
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
                    reloc_vas.append(image_base + page_rva + (entry & 0x0FFF))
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
        "reloc_rva": reloc_rva,
        "reloc_size": reloc_size,
        "_reloc_target_vas": reloc_vas,
    }


def discover_functions_pe(data: bytes, pe: dict) -> dict:
    text_sec = next(s for s in pe["sections"] if s["name"] == ".text")
    text_va = text_sec["va"]
    text_end = text_va + text_sec["raw_size"]
    text_raw = text_sec["raw_off"]
    text_bytes = data[text_raw:text_raw + text_sec["raw_size"]]
    image_base = pe["image_base"]

    def va_to_off(va: int) -> int | None:
        rva = va - image_base
        for s in pe["sections"]:
            if s["rva"] <= rva < s["rva"] + s["raw_size"]:
                return s["raw_off"] + (rva - s["rva"])
        return None

    prologues: set[int] = set()
    idx = 0
    while True:
        pos = text_bytes.find(b"\x55\x8b\xec", idx)
        if pos == -1:
            break
        prologues.add(text_va + pos)
        idx = pos + 1

    reloc_code_ptrs: set[int] = set()
    for va in pe["_reloc_target_vas"]:
        off = va_to_off(va)
        if off is not None and off + 4 <= len(data):
            ptr = struct.unpack_from("<I", data, off)[0]
            if text_va <= ptr < text_end:
                reloc_code_ptrs.add(ptr)

    call_targets: set[int] = set()
    n = len(text_bytes)
    for i in range(n - 5):
        if text_bytes[i] == 0xE8:
            rel = struct.unpack_from("<i", text_bytes, i + 1)[0]
            tgt = (text_va + i + 5 + rel) & 0xFFFFFFFF
            if text_va <= tgt < text_end:
                call_targets.add(tgt)

    all_high_conf = sorted({pe["entry_va"]} | prologues | (reloc_code_ptrs & (prologues | call_targets)))
    return {
        "sha256": pe["sha256"],
        "entry_va": f"0x{pe['entry_va']:08x}",
        "text_range": [f"0x{text_va:08x}", f"0x{text_end:08x}"],
        "counts": {
            "prologues_55_8b_ec": len(prologues),
            "reloc_code_ptrs_raw": len(reloc_code_ptrs),
            "call_rel32_targets_raw": len(call_targets),
            "high_confidence_fns": len(all_high_conf),
            "vtable_callback_candidates": len(reloc_code_ptrs & prologues),
        },
        "sample_first_16": [f"0x{va:08x}" for va in all_high_conf[:16]],
        "functions": all_high_conf,
    }


def emit_iat_table(pe: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_c = out_dir / "recomp_iat_table.c"
    lines = [
        "/* AUTO-GENERATED by recomp/tools/x86recomp_lift.py */",
        '#include "recomp_import_dispatch.h"',
        "",
        "int recomp_register_all_imports(void) {",
        "    int ok = 0;",
    ]
    for e in pe["iat_map"]:
        dll = json.dumps(e["dll"], ensure_ascii=True)
        sym = json.dumps(e["symbol"], ensure_ascii=True)
        lines.append(f"    if (recomp_bind_any_shim(0x{e['iat_va']:08x}u, {dll}, {sym}) == 0) ++ok;")
    lines.extend([
        "    return ok;",
        "}",
        "",
    ])
    out_c.write_text("\n".join(lines), encoding="utf-8")
    return out_c


def lift_with_capstone(data: bytes, pe: dict, out_dir: Path, max_funcs: int) -> int:
    try:
        from capstone import CS_ARCH_X86, CS_MODE_32, Cs
    except ImportError:
        print("ERROR: capstone is required for --lift mode (pip install capstone)", file=sys.stderr)
        return 2

    disc = discover_functions_pe(data, pe)
    text_sec = next(s for s in pe["sections"] if s["name"] == ".text")
    text_va = text_sec["va"]
    text_end = text_va + text_sec["vsize"]
    text_bytes = data[text_sec["raw_off"]:text_sec["raw_off"] + text_sec["raw_size"]]
    iat_set = {e["iat_va"] for e in pe["iat_map"]}

    md = Cs(CS_ARCH_X86, CS_MODE_32)
    queue = list(disc["functions"])
    seen: set[int] = set()
    funcs: list[tuple[int, list[tuple[int, str, str]]]] = []

    while queue and len(funcs) < max_funcs:
        fn_va = queue.pop(0)
        if fn_va in seen or not (text_va <= fn_va < text_end):
            continue
        seen.add(fn_va)
        off = fn_va - text_va
        insns: list[tuple[int, str, str]] = []
        for insn in md.disasm(text_bytes[off:off + 4096], fn_va):
            insns.append((insn.address, insn.mnemonic, insn.op_str))
            if insn.mnemonic == "call" and insn.op_str.startswith("0x"):
                try:
                    tgt = int(insn.op_str, 16)
                    if text_va <= tgt < text_end and tgt not in seen:
                        queue.append(tgt)
                except ValueError:
                    pass
            if insn.mnemonic in ("ret", "retn"):
                break
        funcs.append((fn_va, insns))

    out_dir.mkdir(parents=True, exist_ok=True)
    header = out_dir / "recomp_funcs.h"
    source = out_dir / "recomp_funcs.c"
    h_lines = ["#pragma once", '#include "recomp_runtime.h"', "", "void recomp_register_all_fns(void);", ""]
    c_lines = ['#include "recomp_funcs.h"', ""]
    for fn_va, insns in funcs:
        h_lines.append(f"void fn_{fn_va:08x}(RecompCtx* ctx);")
        c_lines.append(emit_function(fn_va, insns, iat_set=iat_set))
        c_lines.append("")
    c_lines.append("void recomp_register_all_fns(void) {")
    for fn_va, _ in funcs:
        c_lines.append(f"    (void)recomp_register_fn(0x{fn_va:08x}u, fn_{fn_va:08x});")
    c_lines.append("}")
    header.write_text("\n".join(h_lines) + "\n", encoding="utf-8")
    source.write_text("\n".join(c_lines) + "\n", encoding="utf-8")
    iat_c = emit_iat_table(pe, out_dir)
    print(f"LIFTED: {len(funcs)} functions -> {source}, IAT table -> {iat_c}")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dry-run-pe", metavar="EXE")
    group.add_argument("--discover-fns", metavar="EXE")
    group.add_argument("--emit-iat-only", metavar="EXE")
    group.add_argument("--lift", metavar="EXE")
    parser.add_argument("--out", metavar="DIR", default="recomp/gen")
    parser.add_argument("--max-funcs", type=int, default=2000)
    args = parser.parse_args(argv)

    exe_path = Path(args.dry_run_pe or args.discover_fns or args.emit_iat_only or args.lift)
    if not exe_path.is_file():
        print(f"ERROR: EXE not found: {exe_path}", file=sys.stderr)
        return 1
    data = exe_path.read_bytes()
    pe = parse_pe32(data)
    if args.dry_run_pe:
        print(json.dumps({
            "sha256": pe["sha256"],
            "image_base": f"0x{pe['image_base']:08x}",
            "entry_va": f"0x{pe['entry_va']:08x}",
            "iat_count": pe["iat_count"],
            "reloc_highlow_count": pe["reloc_highlow_count"],
            "sections": len(pe["sections"]),
        }, indent=2))
        return 0
    if args.discover_fns:
        disc = discover_functions_pe(data, pe)
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        out_json = out_dir / "recomp_fn_map.json"
        summary = {k: v for k, v in disc.items() if k != "functions"}
        out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))
        return 0
    if args.emit_iat_only:
        iat_c = emit_iat_table(pe, Path(args.out))
        print(f"EMITTED IAT table ({pe['iat_count']} slots): {iat_c}")
        return 0
    return lift_with_capstone(data, pe, Path(args.out), args.max_funcs)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
