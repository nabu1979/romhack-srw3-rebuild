#!/usr/bin/env python3
"""Pure preparation tests with self-authored synthetic C, never game data."""
# SPDX-License-Identifier: MIT
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import prepare_owned_source as prep

HERE = Path(__file__).resolve().parent
FLUSH = "#ifdef PSX_ENABLE_BLOCK_CYCLES\n    psx_cyc_bb_defer_flush();\n#endif\n"


def synthetic_sources():
    """Minimal integration grammar, not reconstructed guest instructions."""
    a = prep.INCLUDE + """
void func_8009426C(CPUState* cpu)
{
    if (cpu->pc == 0x80094624u) goto block_80094624;
block_8009426C:
""" + "#ifdef PSX_ENABLE_BLOCK_CYCLES\n" + prep.slice_anchor("8009426C", 33) + """
    note(1);
block_80094618:
    cpu->gpr[31] = 0x80094624u;
    note(2); /* synthetic delay-slot marker */
""" + FLUSH + prep.cps_anchor("80097F44") + """
block_80094624:
    note(3);
}
"""
    b = prep.INCLUDE + """
void func_80094C70(CPUState* cpu)
{
    if (cpu->pc == 0x80094D40u) goto block_80094D40;
block_80094D24:
    cpu->gpr[31] = 0x80094D40u;
    note(4); /* synthetic delay-slot marker */
""" + FLUSH + prep.cps_anchor("80097CEC") + """
block_80094D40:
    note(5);
}
void func_8009510C(CPUState* cpu)
{
block_80095194:
""" + "#ifdef PSX_ENABLE_BLOCK_CYCLES\n" + prep.slice_anchor("80095194", 12) + """
    note(6); /* original-path sentinel, deliberately not a game instruction */
block_80095758:
    cpu->write_half(4, (unsigned short)cpu->gpr[18]);
    cpu->write_half(2, (unsigned short)cpu->gpr[18]);
    note(7);
}
void untouched_alias(CPUState* cpu)
{
    cpu->write_word(8, 99);
}
"""
    return a, b


class SpliceTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = synthetic_sources()
        self.pa, self.pb = prep.patch_sources(self.a, self.b)

    def test_admission_after_slice_before_first_instruction(self):
        self.assertLess(self.pa.index(prep.slice_anchor("8009426C", 33)), self.pa.index(prep.ADMIT))
        self.assertLess(self.pa.index(prep.ADMIT), self.pa.index("    note(1);"))

    def test_admission_not_at_function_entry(self):
        self.assertLess(self.pa.index("goto block_80094624;"), self.pa.index(prep.ADMIT))

    def test_evasion_after_delay_and_original_flush(self):
        body = prep.function(self.pa, "func_8009426C")
        positions = [body.index(value) for value in (
            "cpu->gpr[31] =", "note(2)", "psx_cyc_bb_defer_flush();",
            "srw_sfc_owned_evasion(cpu)", "psx_check_interrupts_at(cpu, 0x80094624u);",
            prep.cps_anchor("80097F44"))]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(body.count("psx_cyc_bb_defer_flush();"), 1)

    def test_barrier_after_delay_store_and_original_flush(self):
        body = prep.function(self.pb, "func_80094C70")
        positions = [body.index(value) for value in (
            "cpu->gpr[31] =", "note(4)", "psx_cyc_bb_defer_flush();",
            "srw_sfc_owned_barrier(cpu)", "psx_check_interrupts_at(cpu, 0x80094D40u);",
            prep.cps_anchor("80097CEC"))]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(body.count("psx_cyc_bb_defer_flush();"), 1)

    def test_publish_pre_instruction_same_body_jump(self):
        body = prep.function(self.pb, "func_8009510C")
        positions = [body.index(value) for value in (
            prep.slice_anchor("80095194", 12), "srw_sfc_owned_publish(cpu)",
            "psx_cyc_bb_defer_flush();", "psx_check_interrupts_at(cpu, 0x80095758u);",
            "goto block_80095758;", "note(6)", "block_80095758:")]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("cpu->pc = 0x80095758", body)

    def test_original_store_lines_unchanged(self):
        self.assertEqual(prep.stores(self.a), prep.stores(self.pa))
        self.assertEqual(prep.stores(self.b), prep.stores(self.pb))

    def test_alias_is_untouched(self):
        self.assertEqual(prep.function(self.b, "untouched_alias"), prep.function(self.pb, "untouched_alias"))

    def test_declarations_follow_header(self):
        for text in (self.pa, self.pb):
            self.assertLess(text.index(prep.INCLUDE), text.index("extern int srw_sfc_owned_"))
            self.assertIn("(CPUState*);", text)
            self.assertIn("PSX_OVERLAY_DLL_BUILD", text)
            self.assertIn("PSX_COSIM", text)
            self.assertIn("PSX_PGXP", text)

    def test_no_fictitious_guest_cycle_steps_added(self):
        for text in (prep.ADMIT, prep.PUBLISH, prep.bypass("evasion", "80094624")):
            self.assertNotIn("psx_cyc_step", text)
            self.assertNotIn("psx_icache_fetch", text)

    def test_no_direct_register_or_ram_publication_in_splice(self):
        for text in (prep.ADMIT, prep.PUBLISH, prep.bypass("barrier", "80094D40")):
            self.assertNotIn("cpu->gpr[", text)
            self.assertNotIn("write_half", text)

    def test_repatch_rejected(self):
        with self.assertRaisesRegex(ValueError, "already patched"):
            prep.patch_sources(self.pa, self.pb)

    def test_missing_admission_anchor_rejected(self):
        with self.assertRaisesRegex(ValueError, "admission slice"):
            prep.patch_sources(self.a.replace("33u", "32u"), self.b)

    def test_duplicate_admission_anchor_rejected(self):
        with self.assertRaisesRegex(ValueError, "admission slice"):
            prep.patch_sources(self.a + prep.slice_anchor("8009426C", 33), self.b)

    def test_missing_helper_transfer_rejected(self):
        with self.assertRaisesRegex(ValueError, "evasion transfer"):
            prep.patch_sources(self.a.replace("CPS jal -> 0x80097F44", "changed"), self.b)

    def test_missing_publish_anchor_rejected(self):
        with self.assertRaisesRegex(ValueError, "publish slice"):
            prep.patch_sources(self.a, self.b.replace("12u", "11u"))

    def test_duplicate_helper_in_other_function_untouched(self):
        extra = "void other(CPUState* cpu)\n{\n" + prep.cps_anchor("80097F44") + "}\n"
        result, _ = prep.patch_sources(self.a + extra, self.b)
        self.assertTrue(result.endswith(extra))

    def test_unpinned_semantics_rejected(self):
        with self.assertRaisesRegex(ValueError, "Semantic block differs"):
            prep.verify_structure(self.a, self.b, "")


class PathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=".pure-prepare-", dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "public"
        self.private = self.base / "private"
        self.root.mkdir()
        self.private.mkdir()
        self.input_dir = self.private / "generated"
        self.input_dir.mkdir()
        self.source = self.input_dir / "source.c"
        self.source.write_text("synthetic")

    def test_private_new_destination_allowed(self):
        root, output = prep.private_destination(self.root, self.private / "trial", [self.source])
        self.assertEqual(root, self.root)
        self.assertEqual(output, self.private / "trial")

    def test_public_output_rejected(self):
        with self.assertRaisesRegex(ValueError, "private root"):
            prep.private_destination(self.root, self.root / "trial", [self.source])

    def test_input_directory_output_rejected(self):
        with self.assertRaisesRegex(ValueError, "input directory"):
            prep.private_destination(self.root, self.input_dir / "trial", [self.source])

    def test_existing_output_rejected(self):
        target = self.private / "trial"
        target.mkdir()
        with self.assertRaisesRegex(ValueError, "already exists"):
            prep.private_destination(self.root, target, [self.source])

    def test_symlink_escape_rejected(self):
        (self.private / "escape").symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "private root"):
            prep.private_destination(self.root, self.private / "escape" / "trial", [self.source])

    def test_missing_parent_rejected(self):
        with self.assertRaisesRegex(ValueError, "parent must already exist"):
            prep.private_destination(self.root, self.private / "missing" / "trial", [self.source])

    def test_cmake_injection_rejected(self):
        with self.assertRaisesRegex(ValueError, "CMake path"):
            prep.private_destination(self.root / "bad$root", self.private / "trial", [self.source])

    def test_identity_mismatch_emits_nothing(self):
        with self.assertRaisesRegex(ValueError, "identity differs: BOOT"):
            prep.verify(self.source, self.source, self.source, self.source)
        self.assertEqual(self.source.read_text(), "synthetic")
        self.assertEqual(sorted(p.name for p in self.private.iterdir()), ["generated"])

    def test_missing_component_emits_nothing(self):
        with self.assertRaisesRegex(ValueError, "Missing component"):
            prep.prepare(self.source, self.source, self.source, self.source,
                         self.root, self.private / "trial")
        self.assertFalse((self.private / "trial").exists())

    def test_component_fragment_exact_sources(self):
        for relative in prep.SOURCES:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("// synthetic\n")
        fragment = prep.cmake_fragment(self.root)
        self.assertEqual(fragment.count('.cpp"'), len(prep.SOURCES))
        self.assertNotIn("sfc-core-trial/runtime_bridge.cpp", fragment)
        self.assertNotIn("dispatch.c", fragment)

    def test_cli_requires_explicit_mode(self):
        argv = ["prepare", "--boot", str(self.source), "--shard136", str(self.source),
                "--shard137", str(self.source), "--dispatch", str(self.source)]
        with patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as failure:
                prep.main()
        self.assertEqual(failure.exception.code, 2)


class SyntheticNativeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C compiler not available")
    def test_synthetic_cps_order_and_publication(self):
        # Only this self-authored integration grammar is compiled. Real pinned
        # shards are neither read nor compiled by this test suite.
        header = """#ifndef SYNTHETIC_HEADER
#define SYNTHETIC_HEADER
typedef struct CPUState {
    unsigned pc, gpr[32];
    void (*write_half)(unsigned,unsigned short);
    void (*write_word)(unsigned,unsigned);
} CPUState;
void note(unsigned);
int psx_slice_block(CPUState*,unsigned,unsigned,int);
void psx_cyc_bb_defer_flush(void);
void psx_check_interrupts_at(CPUState*,unsigned);
#endif
"""
        harness = """#include "SLPS_025.30_decls.h"
#include <assert.h>
#include <string.h>
static unsigned active, events[64], count;
static CPUState* expected;
void note(unsigned x) { events[count++]=x; }
int psx_slice_block(CPUState* c,unsigned a,unsigned b,int d) { assert(c==expected); return 0; }
void psx_cyc_bb_defer_flush(void) { note(10); }
void psx_check_interrupts_at(CPUState* c,unsigned a) { assert(c==expected); note(a); }
int srw_sfc_owned_admit(CPUState* c) { assert(c==expected); note(11); return active; }
int srw_sfc_owned_evasion(CPUState* c) { assert(c==expected); assert(c->gpr[31]==0x80094624u); note(12); return active; }
int srw_sfc_owned_barrier(CPUState* c) { assert(c==expected); assert(c->gpr[31]==0x80094D40u); note(13); return active; }
int srw_sfc_owned_publish(CPUState* c) { assert(c==expected); note(14); if(active)c->gpr[18]=321; return active; }
static void wh(unsigned a,unsigned short b) { note(20+a); note(b); }
static void ww(unsigned a,unsigned b) { note(30+a); note(b); }
void func_8009426C(CPUState*);
void func_80094C70(CPUState*);
void func_8009510C(CPUState*);
static void check(const unsigned* values,unsigned n) { assert(count==n); assert(!memcmp(events,values,n*sizeof(unsigned))); count=0; }
int main(void) {
 CPUState c={0}; expected=&c; c.write_half=wh; c.write_word=ww;
 active=1; func_8009426C(&c);
 {unsigned e[]={11,1,2,10,12,0x80094624u};check(e,6);} assert(c.pc==0x80094624u);
 func_8009426C(&c); {unsigned e[]={3};check(e,1);}
 c.pc=0; active=0; func_8009426C(&c);
 {unsigned e[]={11,1,2,10,12,0x80097F44u};check(e,6);} assert(c.pc==0x80097F44u);
 c.pc=0; active=1; func_80094C70(&c);
 {unsigned e[]={4,10,13,0x80094D40u};check(e,4);} assert(c.pc==0x80094D40u);
 func_80094C70(&c); {unsigned e[]={5};check(e,1);}
 c.pc=0; active=0; func_80094C70(&c);
 {unsigned e[]={4,10,13,0x80097CECu};check(e,4);} assert(c.pc==0x80097CECu);
 c.pc=0; active=1; func_8009510C(&c);
 {unsigned e[]={14,10,0x80095758u,24,321,22,321,7};check(e,8);}
 assert(c.pc==0); active=0; c.gpr[18]=17; func_8009510C(&c);
 {unsigned e[]={14,6,24,17,22,17,7};check(e,7);}
 return 0;
}
"""
        with tempfile.TemporaryDirectory(prefix=".pure-cps-", dir=HERE) as temporary:
            directory = Path(temporary)
            a, b = prep.patch_sources(*synthetic_sources())
            for name, content in (("SLPS_025.30_decls.h", header), ("a.c", a), ("b.c", b), ("test.c", harness)):
                (directory / name).write_text(content)
            command = [shutil.which("cc"), "-std=c11", "-DPSX_ENABLE_BLOCK_CYCLES", "-O2",
                       str(directory / "a.c"), str(directory / "b.c"), str(directory / "test.c"),
                       "-o", str(directory / "pure-test")]
            result = subprocess.run(command, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(directory / "pure-test")], text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for feature in ("PSX_OVERLAY_DLL_BUILD", "PSX_COSIM", "PSX_PGXP=1"):
                result = subprocess.run(command + ["-D" + feature], text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("requires static native", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
