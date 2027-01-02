#!/usr/bin/env python3
"""x86-32 -> portable C11 instruction emitter (v5) for feat/x86recomp-mixedbag.

Covers:
  - Registers: eax, ecx, edx, ebx, esp, ebp, esi, edi (plus al/cl/dl/bl for setcc)
  - Memory operands:
      * qword/dword/word/byte ptr [0xABS]
      * qword/dword/word/byte ptr [reg], [reg + imm], [reg - imm]
      * qword/dword/word/byte ptr [base + idx*scale (+|- imm)] (SIB!)
  - Data/ALU: mov, movzx, movsx, lea (incl. SIB), xchg, push, pop, pushad, popad, leave,
              inc, dec, neg, not, add, sub, xor, and, or, shl/sal, shr, sar, rol, ror,
              bt, imul (2/3-op), mul, div, idiv, cdq, cbw, cwde, cmp, test, nop, cld, std,
              setcc, cmovcc, movsb, stosb, rep movsb, rep stosb, rep movsd, rep stosd
  - x87 FPU: fld, fst, fstp, fild, fistp, fadd/faddp, fsub/fsubp, fsubr,
             fmul/fmulp, fdiv/fdivp, fdivr, fcomp/fcompp, ftst, fxch,
             fnstsw/fstsw, fldz, fld1, fchs, fabs
  - Calls/returns: direct call, IAT call dword ptr [0xABS], indirect call/jmp (recomp_call_indirect), ret/retn
  - Intra-function control flow: jmp, je/jz, jne/jnz, jb/jc, jae/jnc, ja, jbe, jl, jge, jle, jg
  - Accurate CF/ZF/SF/OF flags on add/sub/cmp.
"""

from __future__ import annotations

import re

REGS32 = {"eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi"}
REGS8_LOW = {"al": "eax", "cl": "ecx", "dl": "edx", "bl": "ebx"}
IMM_RE = re.compile(r"^(?:0x[0-9a-fA-F]+|\d+|-\d+|-0x[0-9a-fA-F]+)$")
MEM_ABS_RE = re.compile(r"^(qword|dword|word|byte) ptr \[(0x[0-9a-fA-F]+)\]$")
MEM_REG_RE = re.compile(
    r"^(qword|dword|word|byte) ptr \[(eax|ecx|edx|ebx|esp|ebp|esi|edi)(?:\s*([+-])\s*(0x[0-9a-fA-F]+|\d+))?\]$"
)
MEM_SIB_RE = re.compile(
    r"^(qword|dword|word|byte) ptr \[(eax|ecx|edx|ebx|esp|ebp|esi|edi)\s*\+\s*"
    r"(eax|ecx|edx|ebx|esp|ebp|esi|edi)(?:\s*\*\s*([1248]))?(?:\s*([+-])\s*(0x[0-9a-fA-F]+|\d+))?\]$"
)
LEA_REG_RE = re.compile(
    r"^\[(eax|ecx|edx|ebx|esp|ebp|esi|edi)(?:\s*([+-])\s*(0x[0-9a-fA-F]+|\d+))?\]$"
)
LEA_SIB_RE = re.compile(
    r"^\[(eax|ecx|edx|ebx|esp|ebp|esi|edi)\s*\+\s*"
    r"(eax|ecx|edx|ebx|esp|ebp|esi|edi)(?:\s*\*\s*([1248]))?(?:\s*([+-])\s*(0x[0-9a-fA-F]+|\d+))?\]$"
)
FPU_ST_RE = re.compile(r"^st\((\d)\)$")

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

CC_COND = {
    "e": "ctx->zf",
    "z": "ctx->zf",
    "ne": "!ctx->zf",
    "nz": "!ctx->zf",
    "b": "ctx->cf",
    "c": "ctx->cf",
    "ae": "!ctx->cf",
    "nc": "!ctx->cf",
    "a": "(!ctx->cf && !ctx->zf)",
    "be": "(ctx->cf || ctx->zf)",
    "l": "(ctx->sf != ctx->of)",
    "ge": "(ctx->sf == ctx->of)",
    "le": "(ctx->zf || (ctx->sf != ctx->of))",
    "g": "(!ctx->zf && (ctx->sf == ctx->of))",
    "s": "ctx->sf",
    "ns": "!ctx->sf",
}


def _sib_expr(base: str, idx: str, scale: str | None, sign: str | None, disp: str | None) -> str:
    sc = int(scale) if scale else 1
    term = f"(ctx->{idx} * {sc}u)" if sc != 1 else f"ctx->{idx}"
    expr = f"(ctx->{base} + {term})"
    if disp:
        val = int(disp, 0) & 0xFFFFFFFF
        expr = f"({expr} {sign} 0x{val:x}u)"
    return expr


def _parse_mem(op: str) -> tuple[str, str] | None:
    op = op.strip()
    m_abs = MEM_ABS_RE.match(op)
    if m_abs:
        return m_abs.group(1), f"0x{int(m_abs.group(2), 16):08x}u"
    m_sib = MEM_SIB_RE.match(op)
    if m_sib:
        width, base, idx, scale, sign, disp = m_sib.groups()
        return width, _sib_expr(base, idx, scale, sign, disp)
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
        if width == "byte":
            return f"(uint32_t)recomp_r8(ctx, {addr})"
    return None


def _parse_fpu_rval(op: str) -> str | None:
    op = op.strip().lower()
    if op == "st":
        return "recomp_fpu_get(ctx, 0)"
    mst = FPU_ST_RE.match(op)
    if mst:
        return f"recomp_fpu_get(ctx, {int(mst.group(1))})"
    pm = _parse_mem(op)
    if pm is not None:
        width, addr = pm
        if width == "dword":
            return f"(double)recomp_r32_f32(ctx, {addr})"
        if width == "qword":
            return f"recomp_r64_f64(ctx, {addr})"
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

    if m == "cld":
        return ["ctx->df = 0u;"]
    if m == "std":
        return ["ctx->df = 1u;"]
    if m == "cdq":
        return ["ctx->edx = ((int32_t)ctx->eax < 0) ? 0xffffffffu : 0u;"]
    if m == "cbw":
        return ["ctx->eax = (ctx->eax & ~0xffffu) | ((uint32_t)(uint16_t)(int16_t)(int8_t)(ctx->eax & 0xffu));"]
    if m == "cwde":
        return ["ctx->eax = (uint32_t)(int32_t)(int16_t)(ctx->eax & 0xffffu);"]
    if m == "leave":
        return ["ctx->esp = ctx->ebp;", "ctx->ebp = recomp_pop32(ctx);"]
    if m == "pushad":
        return [
            "{ uint32_t _sp = ctx->esp;",
            "  recomp_push32(ctx, ctx->eax); recomp_push32(ctx, ctx->ecx);",
            "  recomp_push32(ctx, ctx->edx); recomp_push32(ctx, ctx->ebx);",
            "  recomp_push32(ctx, _sp);      recomp_push32(ctx, ctx->ebp);",
            "  recomp_push32(ctx, ctx->esi); recomp_push32(ctx, ctx->edi); }",
        ]
    if m == "popad":
        return [
            "ctx->edi = recomp_pop32(ctx); ctx->esi = recomp_pop32(ctx);",
            "ctx->ebp = recomp_pop32(ctx); (void)recomp_pop32(ctx);",
            "ctx->ebx = recomp_pop32(ctx); ctx->edx = recomp_pop32(ctx);",
            "ctx->ecx = recomp_pop32(ctx); ctx->eax = recomp_pop32(ctx);",
        ]

    if m == "xchg" and len(ops) == 2 and ops[0] in REGS32 and ops[1] in REGS32:
        return [f"{{ uint32_t _t = ctx->{ops[0]}; ctx->{ops[0]} = ctx->{ops[1]}; ctx->{ops[1]} = _t; }}"]

    if m == "movsb" and not ops:
        return [
            "recomp_w8(ctx, ctx->edi, recomp_r8(ctx, ctx->esi));",
            "{ uint32_t _step = ctx->df ? (uint32_t)-1 : 1u; ctx->esi += _step; ctx->edi += _step; }",
        ]
    if m == "stosb" and not ops:
        return [
            "recomp_w8(ctx, ctx->edi, (uint8_t)(ctx->eax & 0xffu));",
            "ctx->edi += ctx->df ? (uint32_t)-1 : 1u;",
        ]
    if m == "rep movsb" and not ops:
        return [
            "while (ctx->ecx) {",
            "    recomp_w8(ctx, ctx->edi, recomp_r8(ctx, ctx->esi));",
            "    uint32_t _step = ctx->df ? (uint32_t)-1 : 1u;",
            "    ctx->esi += _step; ctx->edi += _step; ctx->ecx--;",
            "}",
        ]
    if m == "rep stosb" and not ops:
        return [
            "while (ctx->ecx) {",
            "    recomp_w8(ctx, ctx->edi, (uint8_t)(ctx->eax & 0xffu));",
            "    ctx->edi += ctx->df ? (uint32_t)-1 : 1u; ctx->ecx--;",
            "}",
        ]
    if m == "rep movsd" and not ops:
        return [
            "while (ctx->ecx) {",
            "    recomp_w32(ctx, ctx->edi, recomp_r32(ctx, ctx->esi));",
            "    uint32_t _step = ctx->df ? (uint32_t)-4 : 4u;",
            "    ctx->esi += _step; ctx->edi += _step; ctx->ecx--;",
            "}",
        ]
    if m == "rep stosd" and not ops:
        return [
            "while (ctx->ecx) {",
            "    recomp_w32(ctx, ctx->edi, ctx->eax);",
            "    uint32_t _step = ctx->df ? (uint32_t)-4 : 4u;",
            "    ctx->edi += _step; ctx->ecx--;",
            "}",
        ]

    if m.startswith("set") and m[3:] in CC_COND and len(ops) == 1:
        cond = CC_COND[m[3:]]
        if ops[0] in REGS8_LOW:
            r32 = REGS8_LOW[ops[0]]
            return [f"ctx->{r32} = (ctx->{r32} & ~0xffu) | (({cond}) ? 1u : 0u);"]
        pm = _parse_mem(ops[0])
        if pm is not None and pm[0] == "byte":
            return [f"recomp_w8(ctx, {pm[1]}, ({cond}) ? 1u : 0u);"]

    if m.startswith("cmov") and m[4:] in CC_COND and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            return [f"if ({CC_COND[m[4:]]}) ctx->{ops[0]} = {src};"]

    if m == "fldz":
        return ["recomp_fpu_push(ctx, 0.0);"]
    if m == "fld1":
        return ["recomp_fpu_push(ctx, 1.0);"]
    if m == "fchs":
        return ["recomp_fpu_set(ctx, 0, -recomp_fpu_get(ctx, 0));"]
    if m == "fabs":
        return ["{ double _v = recomp_fpu_get(ctx, 0); recomp_fpu_set(ctx, 0, _v < 0.0 ? -_v : _v); }"]
    if m == "ftst":
        return ["recomp_fpu_cmp(ctx, recomp_fpu_get(ctx, 0), 0.0);"]
    if m == "fxch":
        idx = 1
        if len(ops) == 1:
            mst = FPU_ST_RE.match(ops[0].lower())
            if mst:
                idx = int(mst.group(1))
        return [
            f"{{ double _a = recomp_fpu_get(ctx, 0), _b = recomp_fpu_get(ctx, {idx});",
            f"  recomp_fpu_set(ctx, 0, _b); recomp_fpu_set(ctx, {idx}, _a); }}",
        ]
    if m in ("fnstsw", "fstsw") and len(ops) == 1 and ops[0].lower() == "ax":
        return ["ctx->eax = (ctx->eax & ~0xffffu) | (uint32_t)ctx->fpu_sw;"]
    if m == "fld" and len(ops) == 1:
        fv = _parse_fpu_rval(ops[0])
        if fv is not None:
            return [f"recomp_fpu_push(ctx, {fv});"]
    if m == "fild" and len(ops) == 1:
        pm = _parse_mem(ops[0])
        if pm is not None:
            w, addr = pm
            if w == "dword":
                return [f"recomp_fpu_push(ctx, (double)(int32_t)recomp_r32(ctx, {addr}));"]
            if w == "qword":
                return [f"recomp_fpu_push(ctx, (double)(int64_t)recomp_r64(ctx, {addr}));"]
    if m in ("fst", "fstp") and len(ops) == 1:
        pop = m == "fstp"
        val_expr = "recomp_fpu_pop(ctx)" if pop else "recomp_fpu_get(ctx, 0)"
        op0 = ops[0].lower()
        mst = FPU_ST_RE.match(op0)
        if mst:
            idx = int(mst.group(1))
            if pop:
                return [f"{{ double _v = recomp_fpu_get(ctx, 0); recomp_fpu_set(ctx, {idx}, _v); (void)recomp_fpu_pop(ctx); }}"]
            return [f"recomp_fpu_set(ctx, {idx}, recomp_fpu_get(ctx, 0));"]
        pm = _parse_mem(ops[0])
        if pm is not None:
            w, addr = pm
            if w == "dword":
                return [f"recomp_w32_f32(ctx, {addr}, (float){val_expr});"]
            if w == "qword":
                return [f"recomp_w64_f64(ctx, {addr}, {val_expr});"]
    if m == "fistp" and len(ops) == 1:
        pm = _parse_mem(ops[0])
        if pm is not None:
            w, addr = pm
            if w == "dword":
                return [f"recomp_w32(ctx, {addr}, (uint32_t)(int32_t)recomp_fpu_pop(ctx));"]
            if w == "qword":
                return [f"recomp_w64(ctx, {addr}, (uint64_t)(int64_t)recomp_fpu_pop(ctx));"]
    if m in ("fadd", "fsub", "fmul", "fdiv") and len(ops) == 1:
        op_sym = {"fadd": "+", "fsub": "-", "fmul": "*", "fdiv": "/"}[m]
        fv = _parse_fpu_rval(ops[0])
        if fv is not None:
            return [f"recomp_fpu_set(ctx, 0, recomp_fpu_get(ctx, 0) {op_sym} ({fv}));"]
    if m in ("fsubr", "fdivr") and len(ops) == 1:
        op_sym = {"fsubr": "-", "fdivr": "/"}[m]
        fv = _parse_fpu_rval(ops[0])
        if fv is not None:
            return [f"recomp_fpu_set(ctx, 0, ({fv}) {op_sym} recomp_fpu_get(ctx, 0));"]
    if m in ("fadd", "fsub", "fmul", "fdiv") and len(ops) == 2:
        op_sym = {"fadd": "+", "fsub": "-", "fmul": "*", "fdiv": "/"}[m]
        d0 = ops[0].lower()
        fv = _parse_fpu_rval(ops[1])
        if d0 in ("st", "st(0)") and fv is not None:
            return [f"recomp_fpu_set(ctx, 0, recomp_fpu_get(ctx, 0) {op_sym} ({fv}));"]
        mst = FPU_ST_RE.match(d0)
        if mst and fv is not None:
            idx = int(mst.group(1))
            return [f"recomp_fpu_set(ctx, {idx}, recomp_fpu_get(ctx, {idx}) {op_sym} ({fv}));"]
    if m in ("faddp", "fsubp", "fmulp", "fdivp"):
        op_sym = {"faddp": "+", "fsubp": "-", "fmulp": "*", "fdivp": "/"}[m]
        if len(ops) == 2 and ops[1].lower() in ("st", "st(0)"):
            mst = FPU_ST_RE.match(ops[0].lower())
            if mst:
                idx = int(mst.group(1))
                return [
                    f"{{ double _a = recomp_fpu_get(ctx, {idx}), _b = recomp_fpu_pop(ctx);",
                    f"  recomp_fpu_set(ctx, {idx - 1 if idx > 0 else 0}, _a {op_sym} _b); }}",
                ]
        elif not ops:
            return [
                f"{{ double _b = recomp_fpu_pop(ctx), _a = recomp_fpu_get(ctx, 0);",
                f"  recomp_fpu_set(ctx, 0, _a {op_sym} _b); }}",
            ]
    if m == "fcomp" and len(ops) == 1:
        fv = _parse_fpu_rval(ops[0])
        if fv is not None:
            return [f"recomp_fpu_cmp(ctx, recomp_fpu_pop(ctx), ({fv}));"]
    if m == "fcompp":
        return ["{ double _a = recomp_fpu_pop(ctx), _b = recomp_fpu_pop(ctx); recomp_fpu_cmp(ctx, _a, _b); }"]

    if m == "lea" and len(ops) == 2 and ops[0] in REGS32:
        ms = LEA_SIB_RE.match(ops[1])
        if ms:
            return [f"ctx->{ops[0]} = {_sib_expr(*ms.groups())};"]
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
            if pm is not None and not ops[1].startswith(("dword ptr", "word ptr", "byte ptr", "qword ptr")):
                width, addr = pm
                if width == "dword":
                    return [f"recomp_w32(ctx, {addr}, {src});"]
                if width == "word":
                    return [f"recomp_w16(ctx, {addr}, (uint16_t)({src}));"]
                if width == "byte":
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

    if m == "rol" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _s = ({src}) & 31u;",
                f"  if (_s) {{ {dst} = ({dst} << _s) | ({dst} >> (32u - _s)); ctx->cf = {dst} & 1u; }} }}",
            ]

    if m == "ror" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            dst = f"ctx->{ops[0]}"
            return [
                f"{{ uint32_t _s = ({src}) & 31u;",
                f"  if (_s) {{ {dst} = ({dst} >> _s) | ({dst} << (32u - _s)); ctx->cf = ({dst} >> 31) & 1u; }} }}",
            ]

    if m == "bt" and len(ops) == 2 and ops[0] in REGS32:
        src = _parse_rval(ops[1])
        if src is not None:
            return [f"ctx->cf = (ctx->{ops[0]} >> (({src}) & 31u)) & 1u;"]

    if m == "mul" and len(ops) == 1:
        src = _parse_rval(ops[0])
        if src is not None:
            return [
                f"{{ uint64_t _p = (uint64_t)ctx->eax * (uint64_t)({src});",
                "  ctx->eax = (uint32_t)_p; ctx->edx = (uint32_t)(_p >> 32);",
                "  ctx->cf = ctx->of = (ctx->edx != 0u); }",
            ]

    if m == "div" and len(ops) == 1:
        src = _parse_rval(ops[0])
        if src is not None:
            return [
                f"{{ uint64_t _num = ((uint64_t)ctx->edx << 32) | ctx->eax; uint32_t _den = ({src});",
                "  ctx->eax = (uint32_t)(_num / _den); ctx->edx = (uint32_t)(_num % _den); }",
            ]

    if m == "idiv" and len(ops) == 1:
        src = _parse_rval(ops[0])
        if src is not None:
            return [
                f"{{ int64_t _num = (int64_t)(((uint64_t)ctx->edx << 32) | ctx->eax); int32_t _den = (int32_t)({src});",
                "  ctx->eax = (uint32_t)(int32_t)(_num / _den); ctx->edx = (uint32_t)(int32_t)(_num % _den); }",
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
            ops[0].startswith(("dword ptr", "word ptr", "byte ptr", "qword ptr"))
            and ops[1].startswith(("dword ptr", "word ptr", "byte ptr", "qword ptr"))
        ):
            return [
                f"{{ uint32_t _a = {lhs}, _b = {rhs}, _r = _a - _b;",
                "  ctx->cf = (_a < _b);",
                "  ctx->of = ((((_a ^ _b) & (_a ^ _r)) >> 31) & 1u);",
                "  ctx->zf = (_r == 0u); ctx->sf = (_r >> 31) & 1u; }",
            ]

    if m == "jmp" and len(ops) == 1:
        if ops[0].startswith("0x"):
            tgt = int(ops[0], 16)
            if local_vas and tgt in local_vas:
                return [f"goto L_{tgt:08x};"]
            return [f"/* TAIL/EXT JMP 0x{tgt:08x} */", f"fn_{tgt:08x}(ctx);", "return;"]
        rv = _parse_rval(ops[0])
        if rv is not None:
            return [f"recomp_call_indirect(ctx, {rv});", "return;"]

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
        rv = _parse_rval(ops[0])
        if rv is not None:
            return [f"recomp_call_indirect(ctx, {rv});"]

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
