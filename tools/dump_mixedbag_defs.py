#!/usr/bin/env python3
"""Extract all 6 Mixed Bag 1.0.4 definition tables from patched PlantsVsZombies(1).exe.

Verified against SHA-256:
  3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9
"""

from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

EXPECTED_PATCHED_SHA256 = "3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9"


class PE32:
    def __init__(self, path: Path) -> None:
        self.data = path.read_bytes()
        self.sha256 = hashlib.sha256(self.data).hexdigest()
        pe_off = struct.unpack_from("<I", self.data, 0x3C)[0]
        if self.data[pe_off : pe_off + 4] != b"PE\x00\x00":
            raise ValueError("Not a valid PE file")
        num_sec = struct.unpack_from("<H", self.data, pe_off + 6)[0]
        opt_size = struct.unpack_from("<H", self.data, pe_off + 20)[0]
        opt_off = pe_off + 24
        self.image_base = struct.unpack_from("<I", self.data, opt_off + 28)[0]
        sec_off = opt_off + opt_size
        self.sections: list[tuple[str, int, int, int, int]] = []
        for i in range(num_sec):
            s = self.data[sec_off + i * 40 : sec_off + (i + 1) * 40]
            name = s[:8].rstrip(b"\x00").decode("latin1")
            vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", s, 8)
            self.sections.append((name, vaddr, vsize, raddr, rsize))

    def va_to_raw(self, va: int) -> int | None:
        rva = va - self.image_base
        for _name, vaddr, _vsize, raddr, rsize in self.sections:
            if vaddr <= rva < vaddr + rsize:
                return raddr + (rva - vaddr)
        return None

    def read_cstr(self, va: int) -> str | None:
        if not (0x00B41000 <= va < 0x00BE8000):
            return None
        raw = self.va_to_raw(va)
        if raw is None or raw >= len(self.data):
            return None
        end = self.data.find(b"\x00", raw, raw + 128)
        if end == -1:
            return None
        raw_s = self.data[raw:end]
        if not raw_s or any(b < 0x20 or b > 0x7E for b in raw_s):
            return None
        return raw_s.decode("ascii")

    def read_struct_table(self, base_va: int, count: int, stride: int) -> list[list[int]]:
        raw = self.va_to_raw(base_va)
        if raw is None:
            raise ValueError(f"VA {base_va:#x} is not in initialized file data")
        n_u32 = stride // 4
        return [
            list(struct.unpack_from(f"<{n_u32}i", self.data, raw + i * stride))
            for i in range(count)
        ]

    def parse_static_init_writes(
        self, init_va: int, max_len: int, base_va: int, count: int, stride: int
    ) -> list[list[int]]:
        raw = self.va_to_raw(init_va)
        if raw is None:
            raise ValueError(f"Init VA {init_va:#x} not found")
        tmp = Path("/tmp/_mb_init_chunk.bin")
        tmp.write_bytes(self.data[raw : raw + max_len])
        res = subprocess.run(
            [
                "objdump",
                "-D",
                "-b",
                "binary",
                "-m",
                "i386",
                "-M",
                "intel",
                f"--adjust-vma={init_va:#x}",
                str(tmp),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        mem: dict[int, int] = {}
        end_va = base_va + count * stride
        for line in res.stdout.splitlines()[7:]:
            m_mov = re.search(r"mov\s+DWORD PTR ds:0x([0-9a-f]+),0x([0-9a-f]+)", line)
            if m_mov:
                addr = int(m_mov.group(1), 16)
                val = int(m_mov.group(2), 16)
                if base_va <= addr < end_va:
                    mem[addr] = val
            if re.search(r"\bret\b", line) and mem:
                break
        rows: list[list[int]] = []
        for i in range(count):
            slot_va = base_va + i * stride
            rows.append([mem.get(slot_va + off, 0) for off in range(0, stride, 4)])
        return rows


def extract_all(exe_path: Path) -> dict:
    pe = PE32(exe_path)

    plants = []
    for i, f in enumerate(pe.read_struct_table(0x00BF0C70, 92, 0x24)):
        plants.append(
            {
                "index": i,
                "mSeedType": f[0],
                "mPlantImage": f[1],
                "mReanimationType": f[2],
                "mPacketIndex": f[3],
                "mSeedCost": f[4],
                "mRefreshTime": f[5],
                "mSubClass": f[6],
                "mLaunchRate": f[7],
                "mPlantName": pe.read_cstr(f[8] & 0xFFFFFFFF),
            }
        )

    zombies = []
    for i, f in enumerate(pe.read_struct_table(0x00BED6F0, 44, 0x24)):
        zombies.append(
            {
                "index": i,
                "mZombieType": f[0],
                "mReanimationType": f[1],
                "mZombieValue": f[2],
                "mStartingLevel": f[3],
                "mFirstAllowedWave": f[4],
                "mPickWeight": f[5],
                "field_0x18": f[6],
                "mZombieName": pe.read_cstr(f[7] & 0xFFFFFFFF),
                "almanac_order_or_field_0x20": f[8],
            }
        )

    gadgets = []
    for i, f in enumerate(pe.read_struct_table(0x00BF52D0, 9, 0x18)):
        name = pe.read_cstr(f[5] & 0xFFFFFFFF)
        gadgets.append(
            {
                "index": i,
                "mGadgetType": f[0],
                "mCost": f[1],
                "field_0x08_ptr": f"{f[2] & 0xFFFFFFFF:#x}",
                "field_0x0c": f[3],
                "field_0x10": f[4],
                "mGadgetName": name,
            }
        )

    perks = []
    for i, f in enumerate(pe.read_struct_table(0x00BF66F8, 15, 0x1C)):
        perks.append(
            {
                "index": i,
                "mPerkType": f[0],
                "field_0x04": f[1],
                "field_0x08": f[2],
                "field_0x0c": f[3],
                "field_0x10": f[4],
                "field_0x14": f[5],
                "mPerkName": pe.read_cstr(f[6] & 0xFFFFFFFF),
            }
        )

    modifiers = []
    for i, f in enumerate(pe.parse_static_init_writes(0x426A90, 0x900, 0x00C3C2F0, 18, 0x24)):
        modifiers.append(
            {
                "index": i,
                "mModifierType": f[0],
                "field_0x04": f[1],
                "field_0x08": f[2],
                "field_0x0c": f[3],
                "mModifierName": pe.read_cstr(f[4] & 0xFFFFFFFF),
                "raw_fields": f,
            }
        )

    decks = []
    for i, f in enumerate(pe.parse_static_init_writes(0x429950, 0x400, 0x00C7EB50, 6, 0x30)):
        decks.append(
            {
                "index": i,
                "mDeckType": f[0],
                "field_0x04": f[1],
                "field_0x28": f[10],
                "mDeckName": pe.read_cstr(f[11] & 0xFFFFFFFF),
                "raw_fields": f,
            }
        )

    return {
        "source_exe_sha256": pe.sha256,
        "matches_expected_1_0_4": pe.sha256 == EXPECTED_PATCHED_SHA256,
        "tables": {
            "gPlantDefs": {"base_va": "0x00bf0c70", "stride": "0x24", "count": 92, "entries": plants},
            "gZombieDefs": {"base_va": "0x00bed6f0", "stride": "0x24", "count": 44, "entries": zombies},
            "gModifierDefs": {"base_va": "0x00c3c2f0", "init_va": "0x00426a90", "stride": "0x24", "count": 18, "entries": modifiers},
            "gDeckDefs": {"base_va": "0x00c7eb50", "init_va": "0x00429950", "stride": "0x30", "count": 6, "entries": decks},
            "gGadgetDefs": {"base_va": "0x00bf52d0", "stride": "0x18", "count": 9, "entries": gadgets},
            "gPerkDefs": {"base_va": "0x00bf66f8", "stride": "0x1c", "count": 15, "entries": perks},
        },
        "verified_zombie_init_constants": {
            "CONEHEAD_ZOMBIE": {"mHelmType": 1, "mHelmHealth": 370, "va": "0x00568c32"},
            "BUCKETHEAD_ZOMBIE": {"mHelmType": 2, "mHelmHealth": 1100, "va": "0x00568c7a"},
            "BRICKHEAD_ZOMBIE": {
                "mZombieType": 4,
                "mHelmType": 11,
                "mHelmHealth": 2200,
                "mZombieValue": 7,
                "mStartingLevel": 6,
                "mFirstAllowedWave": 10,
                "mPickWeight": 1500,
                "va": "0x00568cc2",
            },
        },
    }


def main() -> int:
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <patched_exe> <output_json>", file=sys.stderr)
        return 2
    result = extract_all(Path(sys.argv[1]))
    out = Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out} (SHA match: {result['matches_expected_1_0_4']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
