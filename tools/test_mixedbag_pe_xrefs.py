#!/usr/bin/env python3
"""Unit tests for the dependency-free PE string xref auditor."""
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("audit_mixedbag_pe_xrefs.py")
SPEC = importlib.util.spec_from_file_location("mixedbag_pe_xrefs", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_pe(path):
    data = bytearray(0x400)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 0x84, 0x14C, 1, 0, 0, 0, 224, 0x010F)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x10B)
    struct.pack_into("<I", data, opt + 28, 0x400000)
    section = opt + 224
    data[section:section + 8] = b".rdata\0\0"
    struct.pack_into("<IIII", data, section + 8, 0x200, 0x1000, 0x200, 0x200)
    string_offset = 0x220
    data[string_offset:string_offset + 8] = b"gPlantD\0"
    string_va = 0x400000 + 0x1000 + (string_offset - 0x200)
    struct.pack_into("<I", data, 0x260, string_va)
    path.write_bytes(data)


class PeXrefTests(unittest.TestCase):
    def test_reads_pe32_i386_and_finds_direct_pointer(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.exe"
            make_pe(path)
            report = MODULE.audit(path, ["gPlantD"])
            item = report["strings"][0]
            self.assertTrue(item["found"])
            self.assertEqual(item["string_va"], "0x00401020")
            self.assertEqual(item["references"][0]["va"], "0x00401060")

    def test_reports_missing_string_without_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.exe"
            make_pe(path)
            item = MODULE.audit(path, ["not-present"])["strings"][0]
            self.assertFalse(item["found"])
            self.assertEqual(item["references"], [])

    def test_rejects_non_pe_input(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.exe"
            path.write_bytes(b"not an executable")
            with self.assertRaises(ValueError):
                MODULE.parse_pe(path)


if __name__ == "__main__":
    unittest.main()
