#!/usr/bin/env python3
"""Source-only tests. Mutation candidates exist only in host memory."""
import unittest
import verify_sources as v

class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boot = (v.ROOT / "private/project/disc/SLPS_025.30").read_bytes()
        cls.s136 = (v.ROOT / "private/project/generated/SLPS_025.30_full_136.c").read_text()
        cls.s137 = (v.ROOT / "private/project/generated/SLPS_025.30_full_137.c").read_text()
        cls.s158 = (v.ROOT / "private/project/generated/SLPS_025.30_full_158.c").read_text()

    def test_pinned_evidence(self):
        evidence = v.verify()
        self.assertEqual(evidence["normal_return"], "0x6001")
        self.assertEqual(evidence["subcommand_target"], "0x8009426C")

    def test_boot_mutations(self):
        for address in (0x80011e4f, 0x80011e50, 0x8011de2c, 0x80122770,
                        0x80094bf4, 0x80094c3c, 0x80094c64, 0x80094c68,
                        0x80094c6c, 0x80093520, 0x80093528, 0x80093534,
                        0x80095758, 0x8009575c, 0x80123194):
            altered = bytearray(self.boot)
            altered[address - 0x80010000 + 0x800] ^= 1
            with self.subTest(address=hex(address)), self.assertRaises(ValueError):
                v.derive(bytes(altered), self.s136, self.s137, self.s158)

    def test_generated_v0_changes(self):
        for original, changed in (
            ("\nblock_80093528:", "\nblock_80093528:\n cpu->gpr[2] = 0;"),
            ("\nblock_80094BF4:", "\nblock_80094BF4:\n cpu->gpr[2] = 0;"),
            ("_jt_80094C68 = cpu->gpr[31]", "_jt_80094C68 = cpu->gpr[4]"),
        ):
            self.assertIn(original, self.s136)
            with self.subTest(original=original), self.assertRaises(ValueError):
                v.derive(self.boot, self.s136.replace(original, changed), self.s137, self.s158)

    def test_no_generated_code_or_runtime_dependency_in_module(self):
        code = (v.HERE / "result_guard.cpp").read_text()
        header = (v.HERE / "result_guard.h").read_text()
        for token in ("CPUState", "write_word", "write_half", "write_byte", "psx_", "SDL_",
                      "rand(", "fprintf", "printf", "fopen", "std::ofstream"):
            self.assertNotIn(token, code)
        self.assertIn("const unsigned char* bytes", header)
        self.assertIn("bool original_result_path{}", header)
        self.assertNotIn("325", code)
        self.assertNotIn("357", code)

if __name__ == "__main__":
    unittest.main()
