#!/usr/bin/env python3
"""Coverage & UNLIFTED-mnemonic analyzer for lifted recomp_funcs.c.

Scans a generated C file emitted by x86recomp_lift.py / recomp_codegen.py and outputs
JSON summary: lifted function count, UNLIFTED count, coverage %, and top missing mnemonics.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

FN_RE = re.compile(r"^void fn_([0-9a-fA-F]{8})\(RecompCtx\* ctx\)", re.MULTILINE)
UNLIFTED_RE = re.compile(r"/\*\s*UNLIFTED\s+0x[0-9a-fA-F]{8}:\s*([a-zA-Z0-9_]+)")


def analyze_c_text(text: str, top_n: int = 25) -> dict:
    funcs = FN_RE.findall(text)
    unlisted = UNLIFTED_RE.findall(text)
    counts = collections.Counter(m.lower() for m in unlisted)
    total_lines = sum(1 for ln in text.splitlines() if ln.strip() and not ln.strip().startswith(("/*", "void ", "{", "}")))
    un_count = len(unlisted)
    lifted_est = max(0, total_lines - un_count)
    pct = (100.0 * lifted_est / (lifted_est + un_count)) if (lifted_est + un_count) else 100.0
    return {
        "functions": len(funcs),
        "emitted_lines": lifted_est,
        "unlifted_insns": un_count,
        "coverage_pct_est": round(pct, 2),
        "top_missing_mnemonics": counts.most_common(top_n),
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("c_file", help="Path to generated recomp_funcs.c")
    parser.add_argument("--top", type=int, default=25)
    args = parser.parse_args(argv)
    p = Path(args.c_file)
    if not p.is_file():
        print(f"ERROR: file not found: {p}", file=sys.stderr)
        return 1
    report = analyze_c_text(p.read_text(encoding="utf-8"), top_n=args.top)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
