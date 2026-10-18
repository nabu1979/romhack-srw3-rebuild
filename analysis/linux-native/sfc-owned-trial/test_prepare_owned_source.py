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
SYNTHETIC_HEADER = """#ifndef SYNTHETIC_HEADER
#define SYNTHETIC_HEADER
typedef struct CPUState {
    unsigned pc, gpr[32], saved[32];
    void (*write_half)(unsigned,unsigned short);
    void (*write_word)(unsigned,unsigned);
} CPUState;
void note(unsigned);
int psx_slice_block(CPUState*,unsigned,unsigned,int);
void psx_cyc_bb_defer_flush(void);
void psx_check_interrupts_at(CPUState*,unsigned);
#endif
"""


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
void func_800957A8(CPUState* cpu)
{
    if (cpu->pc != 0u) {
        unsigned continuation = cpu->pc; cpu->pc = 0;
        switch (continuation) {
            case 0x80095824u: goto block_80095824;
            case 0x80095D30u: goto block_80095D30;
            default: break;
        }
    }
block_800957A8:
""" + "#ifdef PSX_ENABLE_BLOCK_CYCLES\n" + prep.slice_anchor("800957A8", 28) + """
    note(40); /* synthetic prologue, not a reconstructed game frame */
    for (unsigned k=16; k<24; ++k) cpu->saved[k] = cpu->gpr[k];
    cpu->saved[29] = cpu->gpr[29];
    cpu->saved[30] = cpu->gpr[30];
    cpu->saved[31] = cpu->gpr[31];
    cpu->gpr[29] -= 16;
    cpu->gpr[16] = 1234;
    cpu->gpr[31] = 0x80095824u;
    cpu->write_word(10, 101);
""" + FLUSH + prep.cps_anchor("80090000") + """
block_80095824:
    if (cpu->gpr[1]) {
""" + FLUSH + prep.cps_anchor("80090004") + """
    }
block_80095D30:
""" + "#ifdef PSX_ENABLE_BLOCK_CYCLES\n" + prep.slice_anchor("80095D30", 31) + """
    cpu->write_word(11, 102); /* synthetic final map-store sentinel */
    for (unsigned k=16; k<24; ++k) cpu->gpr[k] = cpu->saved[k];
    cpu->gpr[29] = cpu->saved[29];
    cpu->gpr[30] = cpu->saved[30];
    cpu->gpr[31] = cpu->saved[31];
    note(41); /* original epilogue completed */
    unsigned _jt_80095DA4 = cpu->gpr[31];
    note(42); /* synthetic delay-slot marker */
""" + FLUSH + prep.COMMIT_RETURN + """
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
        for text in (prep.ADMIT, prep.PUBLISH, prep.bypass("evasion", "80094624"),
                     prep.COMMIT_ENTER, prep.COMMIT_FINISH):
            self.assertNotIn("psx_cyc_step", text)
            self.assertNotIn("psx_icache_fetch", text)

    def test_no_direct_register_or_ram_publication_in_splice(self):
        for text in (prep.ADMIT, prep.PUBLISH, prep.bypass("barrier", "80094D40"),
                     prep.COMMIT_ENTER, prep.COMMIT_FINISH):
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

    def test_commit_enter_after_slice_before_prologue(self):
        body = prep.function(self.pb, "func_800957A8")
        positions = [body.index(value) for value in (
            "goto block_80095824;", prep.slice_anchor("800957A8", 28),
            prep.COMMIT_ENTER, "note(40)", "cpu->gpr[29] -= 16;")]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(body.count(prep.COMMIT_ENTER), 1)

    def test_commit_finish_only_at_final_return_after_flush(self):
        body = prep.function(self.pb, "func_800957A8")
        final = body[body.index("block_80095D30:"):]
        positions = [final.index(value) for value in (
            "cpu->write_word(11, 102);", "cpu->gpr[29] = cpu->saved[29];",
            "unsigned _jt_80095DA4 = cpu->gpr[31];", "note(42)",
            "psx_cyc_bb_defer_flush();", prep.COMMIT_FINISH, prep.COMMIT_RETURN)]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(body.count(prep.COMMIT_FINISH), 1)
        self.assertEqual(final.count("psx_cyc_bb_defer_flush();"), 1)

    def test_commit_hook_results_never_bypass_original_work(self):
        self.assertEqual(prep.COMMIT_ENTER, "    (void)srw_sfc_owned_commit_enter(cpu);\n")
        self.assertEqual(prep.COMMIT_FINISH,
                         "    (void)srw_sfc_owned_commit_finish(cpu, _jt_80095DA4);\n")
        self.assertIn("extern int srw_sfc_owned_commit_finish(CPUState*, unsigned);", self.pb)

    def test_commit_intermediate_transfers_unchanged(self):
        for target in ("80090000", "80090004"):
            self.assertEqual(self.b.count(prep.cps_anchor(target)), 1)
            self.assertEqual(self.pb.count(prep.cps_anchor(target)), 1)
        original = prep.function(self.b, "func_800957A8")
        patched = prep.function(self.pb, "func_800957A8")
        self.assertEqual(original, patched.replace(prep.COMMIT_ENTER, "").replace(prep.COMMIT_FINISH, ""))

    def test_missing_commit_entry_rejected(self):
        with self.assertRaisesRegex(ValueError, "commit entry slice"):
            prep.patch_sources(self.a, self.b.replace("28u", "27u"))

    def test_missing_commit_finish_anchor_rejected(self):
        with self.assertRaisesRegex(ValueError, "commit final return"):
            prep.patch_sources(self.a, self.b.replace("_jt_80095DA4; return;", "_jt_80095DA4; /* changed */ return;"))

    def test_duplicate_commit_finish_anchor_rejected(self):
        changed = self.b.replace(prep.COMMIT_RETURN, prep.COMMIT_RETURN + prep.COMMIT_RETURN)
        with self.assertRaisesRegex(ValueError, "commit final return"):
            prep.patch_sources(self.a, changed)

    def test_similar_finish_outside_commit_is_untouched(self):
        extra = "void another_return(CPUState* cpu)\n{\n" + prep.COMMIT_RETURN + "}\n"
        _, result = prep.patch_sources(self.a, self.b + extra)
        self.assertTrue(result.endswith(extra))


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
    def test_synthetic_commit_lifecycle_forwarding(self):
        # The mock guards prove forwarding and ordering, not the production
        # owner's eligibility rules or exactly-once behavior of guest writers.
        harness = """#include "SLPS_025.30_decls.h"
#include <assert.h>
#include <setjmp.h>
#include <string.h>
static CPUState cpu, before;
static unsigned active, stage, enters, finishes, finish_attempts, writes, interrupts;
static unsigned pause_slice, events[128], count, rejected, latched_target;
static jmp_buf failure;
void note(unsigned x) { assert(count<128); events[count++]=x; }
int psx_slice_block(CPUState* c,unsigned address,unsigned cost,int delay) {
 assert(c==&cpu);
 if(pause_slice==address){pause_slice=0;c->pc=address;return 1;}
 return 0;
}
void psx_cyc_bb_defer_flush(void) { note(10); }
void psx_check_interrupts_at(CPUState* c,unsigned target) {
 assert(c==&cpu); ++interrupts; note(target);
 if(target==before.gpr[31] && active) assert(stage==9 && finishes==1);
}
int srw_sfc_owned_admit(CPUState* c) { return 0; }
int srw_sfc_owned_evasion(CPUState* c) { return 0; }
int srw_sfc_owned_barrier(CPUState* c) { return 0; }
int srw_sfc_owned_publish(CPUState* c) { return 0; }
int srw_sfc_owned_commit_enter(CPUState* c) {
 assert(c==&cpu); note(15);
 if(!active)return 0;
 if(stage!=7){rejected=1;longjmp(failure,1);}
 assert(c->gpr[29]==before.gpr[29] && c->gpr[31]==before.gpr[31]);
 ++enters;stage=8;return 1;
}
int srw_sfc_owned_commit_finish(CPUState* c,unsigned target) {
 assert(c==&cpu); note(16); ++finish_attempts; latched_target=target;
 if(!active)return 0;
 if(stage!=8){rejected=2;longjmp(failure,1);}
 assert(target==before.gpr[31] && c->gpr[29]==before.gpr[29]);
 for(unsigned k=16;k<24;++k)assert(c->gpr[k]==before.gpr[k]);
 assert(c->gpr[30]==before.gpr[30] && c->gpr[31]==before.gpr[31]);
 ++finishes;stage=9;return 1;
}
static void wh(unsigned a,unsigned short b) { ++writes; note(100+a); }
static void ww(unsigned a,unsigned b) { ++writes; note(100+a); }
void func_800957A8(CPUState*);
static void reset(unsigned enabled) {
 memset(&cpu,0,sizeof(cpu));
 for(unsigned k=0;k<32;++k)cpu.gpr[k]=k+100;
 cpu.gpr[1]=0;cpu.gpr[29]=0x800ff000u;cpu.gpr[31]=0x80093528u;
 cpu.write_half=wh;cpu.write_word=ww;before=cpu;
 active=enabled;stage=7;enters=finishes=finish_attempts=writes=interrupts=0;
 pause_slice=count=rejected=latched_target=0;
}
static void finish_from_resume(void) {
 cpu.pc=0x80095824u;cpu.gpr[1]=0;func_800957A8(&cpu);
}
int main(void) {
 /* Slice yield at entry cannot enter or complete the commit. */
 reset(1);pause_slice=0x800957A8u;func_800957A8(&cpu);
 assert(stage==7 && !enters && !finishes && !writes && !count);
 /* A series of intermediate CPS returns remains unfinished indefinitely. */
 func_800957A8(&cpu);assert(stage==8 && enters==1 && !finishes);
 assert(cpu.pc==0x80090000u && writes==1);
 cpu.gpr[1]=1;
 for(unsigned i=0;i<8;++i){cpu.pc=0x80095824u;func_800957A8(&cpu);
  assert(cpu.pc==0x80090004u && stage==8 && enters==1 && !finish_attempts && writes==1);}
 /* Fresh fixture: tail slice does not finish; exact final tail does. */
 reset(1);func_800957A8(&cpu);pause_slice=0x80095D30u;finish_from_resume();
 assert(cpu.pc==0x80095D30u && stage==8 && enters==1 && !finish_attempts && writes==1);
 count=0;func_800957A8(&cpu);
 {unsigned expected[]={111,41,42,10,16,0x80093528u};
  assert(count==6 && !memcmp(events,expected,sizeof(expected)));}
 assert(stage==9 && enters==1 && finishes==1 && writes==2);
 assert(cpu.pc==before.gpr[31] && latched_target==before.gpr[31]);
 for(unsigned k=16;k<24;++k)assert(cpu.gpr[k]==before.gpr[k]);
 assert(cpu.gpr[29]==before.gpr[29] && cpu.gpr[30]==before.gpr[30] && cpu.gpr[31]==before.gpr[31]);
 /* Duplicate entry is forwarded to its guard before prologue/map stores. */
 unsigned old_writes=writes,old_interrupts=interrupts;cpu.pc=0;
 if(setjmp(failure)==0){func_800957A8(&cpu);assert(0);}
 assert(rejected==1 && stage==9 && writes==old_writes && interrupts==old_interrupts);
 /* Duplicate finish reaches its guard and cannot issue the final CPS return. */
 rejected=0;cpu.pc=0x80095D30u;old_interrupts=interrupts;
 if(setjmp(failure)==0){func_800957A8(&cpu);assert(0);}
 assert(rejected==2 && stage==9 && finishes==1 && interrupts==old_interrupts && cpu.pc==0);
 /* Reversed finish-before-enter is likewise forwarded, never silently closed. */
 reset(1);memcpy(cpu.saved,cpu.gpr,sizeof(cpu.saved));cpu.pc=0x80095D30u;
 if(setjmp(failure)==0){func_800957A8(&cpu);assert(0);}
 assert(rejected==2 && stage==7 && !enters && !finishes && !interrupts && cpu.pc==0);
 /* Disabled hooks return zero yet leave all original work and CPS flow intact. */
 reset(0);func_800957A8(&cpu);assert(cpu.pc==0x80090000u && writes==1);
 finish_from_resume();assert(cpu.pc==before.gpr[31] && writes==2 && stage==7);
 assert(!enters && !finishes && finish_attempts==1 && latched_target==before.gpr[31]);
 for(unsigned k=16;k<24;++k)assert(cpu.gpr[k]==before.gpr[k]);
 assert(cpu.gpr[29]==before.gpr[29] && cpu.gpr[30]==before.gpr[30] && cpu.gpr[31]==before.gpr[31]);
 return 0;
}
"""
        with tempfile.TemporaryDirectory(prefix=".pure-commit-cps-", dir=HERE) as temporary:
            directory = Path(temporary)
            a, b = prep.patch_sources(*synthetic_sources())
            for name, content in (("SLPS_025.30_decls.h", SYNTHETIC_HEADER),
                                  ("a.c", a), ("b.c", b), ("test.c", harness)):
                (directory / name).write_text(content)
            for optimization in ("-O0", "-O2"):
                command = [shutil.which("cc"), "-std=c11", "-DPSX_ENABLE_BLOCK_CYCLES", optimization,
                           str(directory / "a.c"), str(directory / "b.c"), str(directory / "test.c"),
                           "-o", str(directory / "pure-test")]
                result = subprocess.run(command, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                result = subprocess.run([str(directory / "pure-test")], text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("cc"), "C compiler not available")
    def test_synthetic_cps_order_and_publication(self):
        # Only this self-authored integration grammar is compiled. Real pinned
        # shards are neither read nor compiled by this test suite.
        header = SYNTHETIC_HEADER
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
int srw_sfc_owned_commit_enter(CPUState* c) { assert(c==expected); return active; }
int srw_sfc_owned_commit_finish(CPUState* c,unsigned target) { assert(c==expected); return active; }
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
