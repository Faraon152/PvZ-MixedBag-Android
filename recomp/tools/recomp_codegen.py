#!/usr/bin/env python3
"""x86-32 -> portable C11 basic-instruction emitter for feat/x86recomp-mixedbag.

Emits compilable C11 statements operating on `RecompCtx* ctx`.
Any instruction not yet lowered becomes an explicit `/* UNLIFTED ... */` comment,
guaranteeing every generated translation unit compiles cleanly under -Werror.
"""

from __future__ import annotations

import re

REGS32 = {"eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi"}
IMM_RE = re.compile(r"^(?:0x[0-9a-fA-F]+|\d+|-\d+|-0x[0-9a-fA-F]+)$")
MEM_ABS_RE = re.compile(r"^dword ptr \[(0x[0-9a-fA-F]+)\]$")


def _parse_val(op: str) -> str | None:
    op = op.strip()
    if op in REGS32:
        return f"ctx->{op}"
    if IMM_RE.match(op):
        val = int(op, 0) & 0xFFFFFFFF
        return f"0x{val:08x}u"
    return None


def _flags_zsf(expr: str) -> list[str]:
    return [
        f"ctx->zf = (({expr}) == 0u);",
        f"ctx->sf = ((({expr}) >> 31) & 1u);",
    ]


def emit_insn(va: int, mnemonic: str, op_str: str, iat_set: set[int] | None = None) -> list[str]:
    m = mnemonic.strip().lower()
    ops = [p.strip() for p in op_str.split(",")] if op_str.strip() else []

    if m == "nop":
        return [f"/* 0x{va:08x}: nop */"]

    if m == "mov" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_val(ops[1])
        if src is not None:
            return [f"ctx->{ops[0]} = {src};"]

    if m == "push" and len(ops) == 1:
        src = _parse_val(ops[0])
        if src is not None:
            return [f"recomp_push32(ctx, {src});"]

    if m == "pop" and len(ops) == 1 and ops[0] in REGS32:
        return [f"ctx->{ops[0]} = recomp_pop32(ctx);"]

    if m == "add" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_val(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _a = {dst}, _b = {src}, _r = _a + _b;",
                "  ctx->cf = (_r < _a);",
                f"  {dst} = _r;",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m == "sub" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_val(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _a = {dst}, _b = {src}, _r = _a - _b;",
                "  ctx->cf = (_a < _b);",
                f"  {dst} = _r;",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m in ("xor", "and", "or") and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_val(ops[1])
        if src is not None:
            op_sym = {"xor": "^", "and": "&", "or": "|"}[m]
            dst = f"ctx->{ops[0]}"
            lines = [f"{dst} {op_sym}= {src};", "ctx->cf = 0u; ctx->of = 0u;"]
            lines.extend(_flags_zsf(dst))
            return lines

    if m == "cmp" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_val(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _a = {dst}, _b = {src}, _r = _a - _b;",
                "  ctx->cf = (_a < _b);",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m == "call" and len(ops) == 1:
        mem_m = MEM_ABS_RE.match(ops[0])
        if mem_m:
            iat_va = int(mem_m.group(1), 16)
            return [f"ctx->eax = recomp_call_import(ctx, 0x{iat_va:08x}u);"]
        if ops[0].startswith("0x"):
            tgt = int(ops[0], 16)
            if iat_set and tgt in iat_set:
                return [f"ctx->eax = recomp_call_import(ctx, 0x{tgt:08x}u);"]
            return [f"fn_{tgt:08x}(ctx);"]

    if m in ("ret", "retn"):
        if len(ops) == 1 and IMM_RE.match(ops[0]):
            n = int(ops[0], 0) & 0xFFFF
            return [f"ctx->esp += 0x{n:x}u;", "return;"]
        return ["return;"]

    return [f"/* UNLIFTED 0x{va:08x}: {mnemonic} {op_str} */"]


def emit_function(fn_va: int, insns: list[tuple[int, str, str]], iat_set: set[int] | None = None) -> str:
    body: list[str] = [f"void fn_{fn_va:08x}(RecompCtx* ctx) {{"]
    for va, mn, op in insns:
        for line in emit_insn(va, mn, op, iat_set=iat_set):
            body.append(f"    {line}")
    body.append("}")
    return "\n".join(body)
