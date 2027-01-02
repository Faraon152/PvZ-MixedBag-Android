#!/usr/bin/env python3
"""x86-32 -> portable C11 instruction emitter (v3) for feat/x86recomp-mixedbag.

Covers:
  - Registers: eax, ecx, edx, ebx, esp, ebp, esi, edi
  - Memory operands: dword/word/byte ptr [reg], [reg + imm], [reg - imm], [0xABS]
  - Data/ALU: mov, movzx, movsx, lea, push, pop, inc, dec, neg, not,
              add, sub, xor, and, or, shl/sal, shr, sar, imul (2/3-op), cmp, test, nop
  - Calls/returns: direct call, IAT call dword ptr [0xABS], ret/retn
  - Intra-function control flow: jmp, je/jz, jne/jnz, jb/jc, jae/jnc, ja, jbe, jl, jge, jle, jg
  - Accurate CF/ZF/SF/OF flags on add/sub/cmp.
"""

from __future__ import annotations

import re

REGS32 = {"eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi"}
IMM_RE = re.compile(r"^(?:0x[0-9a-fA-F]+|\d+|-\d+|-0x[0-9a-fA-F]+)$")
MEM_ABS_RE = re.compile(r"^(dword|word|byte) ptr \[(0x[0-9a-fA-F]+)\]$")
MEM_REG_RE = re.compile(
    r"^(dword|word|byte) ptr \[(eax|ecx|edx|ebx|esp|ebp|esi|edi)(?:\s*([+-])\s*(0x[0-9a-fA-F]+|\d+))?\]$"
)
LEA_REG_RE = re.compile(
    r"^\[(eax|ecx|edx|ebx|esp|ebp|esi|edi)(?:\s*([+-])\s*(0x[0-9a-fA-F]+|\d+))?\]$"
)

JCC_COND = {
    "je": "ctx->zf",
    "jz": "ctx->zf",
    "jne": "!ctx->zf",
    "jnz": "!ctx->zf",
    "jb": "ctx->cf",
    "jc": "ctx->cf",
    "jae": "!ctx->cf",
    "jnc": "!ctx->cf",
    "ja": "(!ctx->cf && !ctx->zf)",
    "jbe": "(ctx->cf || ctx->zf)",
    "jl": "(ctx->sf != ctx->of)",
    "jge": "(ctx->sf == ctx->of)",
    "jle": "(ctx->zf || (ctx->sf != ctx->of))",
    "jg": "(!ctx->zf && (ctx->sf == ctx->of))",
}


def _parse_mem(op: str) -> tuple[str, str] | None:
    op = op.strip()
    m_abs = MEM_ABS_RE.match(op)
    if m_abs:
        return m_abs.group(1), f"0x{int(m_abs.group(2), 16):08x}u"
    m_reg = MEM_REG_RE.match(op)
    if m_reg:
        width, base, sign, disp = m_reg.group(1), m_reg.group(2), m_reg.group(3), m_reg.group(4)
        if not disp:
            return width, f"ctx->{base}"
        val = int(disp, 0) & 0xFFFFFFFF
        return width, f"(ctx->{base} {sign} 0x{val:x}u)"
    return None


def _parse_rval(op: str) -> str | None:
    op = op.strip()
    if op in REGS32:
        return f"ctx->{op}"
    if IMM_RE.match(op):
        return f"0x{int(op, 0) & 0xFFFFFFFF:08x}u"
    pm = _parse_mem(op)
    if pm is not None:
        width, addr = pm
        if width == "dword":
            return f"recomp_r32(ctx, {addr})"
        if width == "word":
            return f"(uint32_t)recomp_r16(ctx, {addr})"
        return f"(uint32_t)recomp_r8(ctx, {addr})"
    return None


def _flags_zsf(expr: str) -> list[str]:
    return [
        f"ctx->zf = (({expr}) == 0u);",
        f"ctx->sf = ((({expr}) >> 31) & 1u);",
    ]


def emit_insn(
    va: int,
    mnemonic: str,
    op_str: str,
    iat_set: set[int] | None = None,
    local_vas: set[int] | None = None,
) -> list[str]:
    m = mnemonic.strip().lower()
    ops = [p.strip() for p in op_str.split(",")] if op_str.strip() else []

    if m == "nop":
        return [f"/* 0x{va:08x}: nop */"]

    if m == "lea" and len(ops) == 2 and ops[0] in REGS32:
        ml = LEA_REG_RE.match(ops[1])
        if ml:
            base, sign, disp = ml.group(1), ml.group(2), ml.group(3)
            if not disp:
                return [f"ctx->{ops[0]} = ctx->{base};"]
            val = int(disp, 0) & 0xFFFFFFFF
            return [f"ctx->{ops[0]} = (ctx->{base} {sign} 0x{val:x}u);"]

    if m == "movzx" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            return [f"ctx->{ops[0]} = {src};"]

    if m == "movsx" and len(ops) == 2 and ops[0] in REGS32:
        pm = _parse_mem(ops[1])
        if pm is not None:
            width, addr = pm
            if width == "byte":
                return [f"ctx->{ops[0]} = (uint32_t)(int32_t)(int8_t)recomp_r8(ctx, {addr});"]
            if width == "word":
                return [f"ctx->{ops[0]} = (uint32_t)(int32_t)(int16_t)recomp_r16(ctx, {addr});"]

    if m == "mov" and len(ops) == 2:
        src = _parse_rval(ops[1])
        if src is not None:
            if ops[0] in REGS32:
                return [f"ctx->{ops[0]} = {src};"]
            pm = _parse_mem(ops[0])
            if pm is not None and not ops[1].startswith(("dword ptr", "word ptr", "byte ptr")):
                width, addr = pm
                if width == "dword":
                    return [f"recomp_w32(ctx, {addr}, {src});"]
                if width == "word":
                    return [f"recomp_w16(ctx, {addr}, (uint16_t)({src}));"]
                return [f"recomp_w8(ctx, {addr}, (uint8_t)({src}));"]

    if m == "push" and len(ops) == 1:
        src = _parse_rval(ops[0])
        if src is not None:
            return [f"recomp_push32(ctx, {src});"]

    if m == "pop" and len(ops) == 1 and ops[0] in REGS32:
        return [f"ctx->{ops[0]} = recomp_pop32(ctx);"]

    if m == "inc" and len(ops) == 1 and ops[0] in REGS32:
        dst = f"ctx->{ops[0]}"
        return [
            f"{{ uint32_t _a = {dst}, _r = _a + 1u;",
            "  ctx->of = (_a == 0x7fffffffu);",
            f"  {dst} = _r;",
            "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
        ]

    if m == "dec" and len(ops) == 1 and ops[0] in REGS32:
        dst = f"ctx->{ops[0]}"
        return [
            f"{{ uint32_t _a = {dst}, _r = _a - 1u;",
            "  ctx->of = (_a == 0x80000000u);",
            f"  {dst} = _r;",
            "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
        ]

    if m == "neg" and len(ops) == 1 and ops[0] in REGS32:
        dst = f"ctx->{ops[0]}"
        return [
            f"{{ uint32_t _a = {dst}, _r = (uint32_t)(0u - _a);",
            "  ctx->cf = (_a != 0u); ctx->of = (_a == 0x80000000u);",
            f"  {dst} = _r;",
            "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
        ]

    if m == "not" and len(ops) == 1 and ops[0] in REGS32:
        return [f"ctx->{ops[0]} = ~ctx->{ops[0]};"]

    if m == "add" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _a = {dst}, _b = {src}, _r = _a + _b;",
                "  ctx->cf = (_r < _a);",
                "  ctx->of = (((~(_a ^ _b) & (_a ^ _r)) >> 31) & 1u);",
                f"  {dst} = _r;",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m == "sub" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _a = {dst}, _b = {src}, _r = _a - _b;",
                "  ctx->cf = (_a < _b);",
                "  ctx->of = ((((_a ^ _b) & (_a ^ _r)) >> 31) & 1u);",
                f"  {dst} = _r;",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m in ("xor", "and", "or") and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            op_sym = {"xor": "^", "and": "&", "or": "|"}[m]
            dst = f"ctx->{ops[0]}"
            lines = [f"{dst} {op_sym}= {src};", "ctx->cf = 0u; ctx->of = 0u;"]
            lines.extend(_flags_zsf(dst))
            return lines

    if m in ("shl", "sal") and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _s = ({src}) & 31u;",
                f"  if (_s) {{ ctx->cf = ({dst} >> (32u - _s)) & 1u; {dst} <<= _s; ctx->zf = ({dst} == 0u); ctx->sf = ({dst} >> 31) & 1u; }} }}",
            ]

    if m == "shr" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _s = ({src}) & 31u;",
                f"  if (_s) {{ ctx->cf = ({dst} >> (_s - 1u)) & 1u; {dst} >>= _s; ctx->zf = ({dst} == 0u); ctx->sf = ({dst} >> 31) & 1u; }} }}",
            ]

    if m == "sar" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _s = ({src}) & 31u;",
                f"  if (_s) {{ ctx->cf = ({dst} >> (_s - 1u)) & 1u; {dst} = (uint32_t)((int32_t){dst} >> _s); ctx->zf = ({dst} == 0u); ctx->sf = ({dst} >> 31) & 1u; }} }}",
            ]

    if m == "imul" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            return [f"ctx->{ops[0]} = (uint32_t)((int32_t)ctx->{ops[0]} * (int32_t)({src}));"]

    if m == "imul" and len(ops) == 3 and ops[0] in REGS32:
        s1 = _parse_rval(ops[1])
        s2 = _parse_rval(ops[2])
        if s1 is not None and s2 is not None:
            return [f"ctx->{ops[0]} = (uint32_t)((int32_t)({s1}) * (int32_t)({s2}));"]

    if m == "test" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            return [
                f"{{ uint32_t _r = ctx->{ops[0]} & ({src});",
                "  ctx->cf = 0u; ctx->of = 0u;",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m == "cmp" and len(ops) == 2:
        lhs = _parse_rval(ops[0])
        rhs = _parse_rval(ops[1])
        if lhs is not None and rhs is not None and not (
            ops[0].startswith(("dword ptr", "word ptr", "byte ptr"))
            and ops[1].startswith(("dword ptr", "word ptr", "byte ptr"))
        ):
            return [
                f"{{ uint32_t _a = {lhs}, _b = {rhs}, _r = _a - _b;",
                "  ctx->cf = (_a < _b);",
                "  ctx->of = ((((_a ^ _b) & (_a ^ _r)) >> 31) & 1u);",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m == "jmp" and len(ops) == 1 and ops[0].startswith("0x"):
        tgt = int(ops[0], 16)
        if local_vas and tgt in local_vas:
            return [f"goto L_{tgt:08x};"]
        return [f"/* TAIL/EXT JMP 0x{tgt:08x} */", f"fn_{tgt:08x}(ctx);", "return;"]

    if m in JCC_COND and len(ops) == 1 and ops[0].startswith("0x"):
        tgt = int(ops[0], 16)
        if local_vas and tgt in local_vas:
            return [f"if ({JCC_COND[m]}) goto L_{tgt:08x};"]

    if m == "call" and len(ops) == 1:
        mem_m = MEM_ABS_RE.match(ops[0])
        if mem_m and mem_m.group(1) == "dword":
            iat_va = int(mem_m.group(2), 16)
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
    local_vas = {va for va, _, _ in insns}
    needed_labels: set[int] = set()
    for _, mn, op in insns:
        m = mn.strip().lower()
        op_s = op.strip()
        if (m == "jmp" or m in JCC_COND) and op_s.startswith("0x"):
            try:
                tgt = int(op_s, 16)
                if tgt in local_vas:
                    needed_labels.add(tgt)
            except ValueError:
                pass

    body: list[str] = [f"void fn_{fn_va:08x}(RecompCtx* ctx) {{"]
    for va, mn, op in insns:
        if va in needed_labels:
            body.append(f"L_{va:08x}: ;")
        for line in emit_insn(va, mn, op, iat_set=iat_set, local_vas=local_vas):
            body.append(f"    {line}")
    body.append("}")
    return "\n".join(body)
