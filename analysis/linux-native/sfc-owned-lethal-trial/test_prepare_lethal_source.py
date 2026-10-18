#!/usr/bin/env python3
"""Self-authored source grammar regressions; no game sources or execution."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
import prepare_lethal_source as prep

# Reuse the existing self-authored six-site fixture read-only, not game C.
with patch.dict(sys.modules, {"prepare_owned_source": prep.v1}):
    spec = importlib.util.spec_from_file_location(
        "_srw_lethal_v1_fixture", Path(prep.v1.__file__).with_name("test_prepare_owned_source.py"))
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)

FLUSH = "#ifdef PSX_ENABLE_BLOCK_CYCLES\n    psx_cyc_bb_defer_flush();\n#endif\n"


def dispatch_entry(address, owner):
    return f"    {{0x{address}u, 0x00000000u, 1u, 1u, func_{owner}}},\n"


def synthetic_kill():
    continuations = [f"{0x80095E00 + 4 * i:08X}" for i in range(35)]
    body = "void func_80095DAC(CPUState* cpu)\n{\n    switch (cpu->pc) {\n"
    body += "".join(f"    case 0x{site}u: goto block_{site};\n" for site in continuations)
    body += "    }\n"
    body += "".join(f"block_{site}:\n    note(80);\n" for site in continuations)
    body += "".join(f"    note(81); /* CPS jal -> 0x{site} */\n" for site in prep.KILL_DIRECT_CALLS)
    body += "    return; /* CPS: jr $ra */\n}\n"
    dispatch = "".join(dispatch_entry(site, "80095DAC") for site in ("80095DAC", *continuations))
    dispatch += "".join(dispatch_entry(site, site) for site in prep.KILL_DIRECT_CALLS)
    return body, dispatch


def synthetic_cleanup():
    def returning(owner, count, ret, continuations):
        body = f"void func_{owner}(CPUState* cpu)\n{{\n    switch (cpu->pc) {{\n"
        body += "".join(f"    case 0x{site}u: goto block_{site};\n" for site in continuations)
        body += "    }\n" + f"block_{owner}:\n#ifdef PSX_ENABLE_BLOCK_CYCLES\n"
        body += prep.v1.slice_anchor(owner, count)
        body += "    note(90); /* original entry sentinel */\n"
        body += "".join(f"block_{site}:\n    note(91);\n" for site in continuations)
        body += "    cpu->write_word(12, 34); /* original cleanup store */\n"
        body += f"    unsigned _jt_{ret} = cpu->gpr[31];\n"
        body += "    note(92); /* original delay-slot sentinel */\n" + FLUSH
        body += prep._return_anchor(ret) + "}\n"
        return body
    sites = [f"{0x8008C300 + 4 * i:08X}" for i in range(8)]
    scan = returning("8008C2D8", 4, "8008C3C8", sites)
    pop = returning("80069F18", 14, "80069F48", ())
    decode = ("void func_80069D38(CPUState* cpu)\n{\nblock_80069D38:\n"
              "#ifdef PSX_ENABLE_BLOCK_CYCLES\n" + prep.v1.slice_anchor("80069D38", 4) +
              "    cpu->write_word(20, 35);\n    cpu->write_word(24, 36);\n"
              "    note(93); /* original decode delay-slot sentinel */\n" + FLUSH + prep.DECODE_RETURN + "}\n")
    dispatch = "".join(dispatch_entry(site, "8008C2D8") for site in ("8008C2D8", *sites))
    dispatch += "".join(dispatch_entry(site, site) for site in ("80069F18", "80069D38", "80069AD4"))
    return prep.v1.INCLUDE + pop + decode, prep.v1.INCLUDE + scan, dispatch


class SpliceRegressions(unittest.TestCase):
    def setUp(self):
        self.a, self.b = fixture.synthetic_sources()
        self.c, self.d, self.dispatch = synthetic_cleanup()

    def test_only_added_six_site_hooks_are_renamed(self):
        original_v1 = (Path(prep.v1.__file__).read_bytes(), prep.v1.ADMIT, prep.v1.BUILD_GUARD)
        result = prep.patch_sources(self.a, self.b)
        for original, proposed, additions in zip((self.a, self.b), result, prep._original_additions()):
            self.assertEqual(prep.v1.stores(original), prep.v1.stores(proposed))
            self.assertNotIn("srw_sfc_owned_", proposed)
            for addition in additions:
                proposed = proposed.replace(prep._lethal_addition(addition), "", 1)
            self.assertEqual(proposed, original)
        self.assertEqual(original_v1, (Path(prep.v1.__file__).read_bytes(), prep.v1.ADMIT, prep.v1.BUILD_GUARD))
        self.assertIn("srw_sfc_lethal_commit_finish(cpu, _jt_80095DA4)", result[1])

    def test_repatching_either_profile_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "already lethal-patched"):
            prep.patch_sources(*prep.patch_sources(self.a, self.b))
        with self.assertRaisesRegex(ValueError, "already patched"):
            prep.patch_sources(*prep.v1.patch_sources(self.a, self.b))
        with self.assertRaisesRegex(ValueError, "already patched"):
            prep.patch_cleanup_sources(*prep.patch_cleanup_sources(self.c, self.d))

    def test_cleanup_hooks_follow_entry_slice_and_return_delay_flush(self):
        c, d = prep.patch_cleanup_sources(self.c, self.d)
        for text, owner, count, ret, hook in (
            (c, "80069F18", 14, "80069F48", "cleanup_pop"),
            (d, "8008C2D8", 4, "8008C3C8", "cleanup_scan"),
        ):
            body = prep.v1.function(text, "func_" + owner)
            points = [body.index(part) for part in (
                prep.v1.slice_anchor(owner, count), f"srw_sfc_lethal_{hook}_enter(cpu)",
                "note(90)", "cpu->write_word", f"unsigned _jt_{ret}", "note(92)",
                "psx_cyc_bb_defer_flush();", f"srw_sfc_lethal_{hook}_finish(cpu, _jt_{ret})",
                prep._return_anchor(ret))]
            self.assertEqual(points, sorted(points))
            self.assertEqual(body.count("psx_cyc_bb_defer_flush();"), 1)
        self.assertEqual(prep.v1.stores(c), prep.v1.stores(self.c))
        self.assertEqual(prep.v1.stores(d), prep.v1.stores(self.d))

    def test_decode_hook_follows_both_stores_delay_and_flush(self):
        c, _ = prep.patch_cleanup_sources(self.c, self.d)
        body = prep.v1.function(c, "func_80069D38")
        points = [body.index(part) for part in (
            "write_word(20", "write_word(24", "note(93)", "psx_cyc_bb_defer_flush();",
            "srw_sfc_lethal_vm_decode_finish(cpu)", prep.DECODE_RETURN)]
        self.assertEqual(points, sorted(points))
        self.assertIn("extern int srw_sfc_lethal_vm_decode_finish(CPUState*);", c)
        self.assertNotIn("srw_sfc_lethal_vm_decode_finish(CPUState*, unsigned)", c)

    def test_missing_or_duplicate_cleanup_anchors_fail_closed(self):
        for bad in (self.c.replace(prep.DECODE_RETURN, ""), self.c.replace(prep.DECODE_RETURN, prep.DECODE_RETURN * 2)):
            with self.assertRaisesRegex(ValueError, "VM decoded return"):
                prep.patch_cleanup_sources(bad, self.d)
        with self.assertRaisesRegex(ValueError, "cleanup_scan return"):
            prep.patch_cleanup_sources(self.c, self.d.replace(prep._return_anchor("8008C3C8"), ""))

    def test_no_unconditional_stop_and_overlay_dispatch_rejection(self):
        for text in (*prep.patch_sources(self.a, self.b), *prep.patch_cleanup_sources(self.c, self.d)):
            self.assertNotIn("#error SFC lethal cleanup guard is not bound to runtime", text)
        guard = prep.BUILD_GUARD
        self.assertEqual(subprocess.run(["cc", "-E", "-x", "c", "-"], input=guard,
                                       text=True, capture_output=True).returncode, 0)
        for value in ("0", "1"):
            result = subprocess.run(["cc", "-E", "-x", "c", "-DPSX_HAS_OVERLAY_DISPATCH=" + value, "-"],
                                    input=guard, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("without overlay dispatch", result.stderr)


class ClosureRegressions(unittest.TestCase):
    def setUp(self):
        self.kill, self.kill_dispatch = synthetic_kill()
        self.c, self.d, self.cleanup_dispatch = synthetic_cleanup()
        self.hashes = {site: prep.v1.sha(prep.v1.function(text, "func_" + site).encode())
                       for site, text in (("8008C2D8", self.d), ("80069F18", self.c), ("80069D38", self.c))}

    def test_kill_body_and_all_dispatch_owners_are_pinned(self):
        with patch.object(prep, "KILL_FUNCTION_SHA", prep.v1.sha(self.kill.encode())):
            report = prep.verify_kill_closure(self.kill, self.kill_dispatch)
            self.assertEqual(report["helper_dispatch_sites_verified"], 36)
            for bad in (self.kill_dispatch.replace("func_8007CEA4", "func_80070000"),
                        self.kill_dispatch + dispatch_entry("80095DAC", "80000000")):
                with self.assertRaisesRegex(ValueError, "dispatch owner differs"):
                    prep.verify_kill_closure(self.kill, bad)
            with self.assertRaisesRegex(ValueError, "body differs"):
                prep.verify_kill_closure(self.kill.replace("note(80)", "note(99)", 1), self.kill_dispatch)

    def test_cleanup_bodies_and_resume_owner_are_pinned(self):
        with patch.object(prep, "CLEANUP_FUNCTION_SHA", self.hashes):
            report = prep.verify_cleanup_structure(self.c, self.d, self.cleanup_dispatch)
            self.assertEqual(report["source_splice_sites"], 5)
            with self.assertRaisesRegex(ValueError, "dispatch owner differs"):
                prep.verify_cleanup_structure(self.c, self.d,
                    self.cleanup_dispatch.replace("func_80069AD4", "func_80069D38"))
            with self.assertRaisesRegex(ValueError, "body differs"):
                prep.verify_cleanup_structure(self.c.replace("write_word(20, 35)", "write_word(20, 99)"),
                                              self.d, self.cleanup_dispatch)

    def test_verify_only_retains_inputs_and_never_reports_runtime_ready(self):
        a, b = fixture.synthetic_sources()
        b += self.kill
        values = (b"synthetic boot", a.encode(), b.encode(),
                  (self.kill_dispatch + self.cleanup_dispatch).encode(), self.c.encode(), self.d.encode())
        with tempfile.TemporaryDirectory() as directory:
            paths = tuple(Path(directory) / str(i) for i in range(6))
            for path, value in zip(paths, values):
                path.write_bytes(value)
            with patch.multiple(prep.v1, BOOT_SHA=prep.v1.sha(values[0]), SHARD136_SHA=prep.v1.sha(values[1]),
                                SHARD137_SHA=prep.v1.sha(values[2]), DISPATCH_SHA=prep.v1.sha(values[3])), \
                 patch.multiple(prep, SHARD122_SHA=prep.v1.sha(values[4]), SHARD133_SHA=prep.v1.sha(values[5]),
                                KILL_FUNCTION_SHA=prep.v1.sha(self.kill.encode()), CLEANUP_FUNCTION_SHA=self.hashes), \
                 patch.object(prep.v1, "verify_structure") as six_site_verifier, \
                 patch.object(prep, "verify_cleanup_call", return_value={"synthetic": True}):
                report, proposals = prep.verify(*paths)
                six_site_verifier.assert_called_once_with(a, b, values[3].decode())
            self.assertFalse(report["runtime_connection_ready"])
            self.assertTrue(report["cleanup_gate_implemented"])
            self.assertFalse(report["generated_source_written"])
            self.assertEqual(len(report["semantic_sites"]), 11)
            self.assertEqual(set(proposals), {"shard122", "shard133", "shard136", "shard137"})
            self.assertEqual(tuple(path.read_bytes() for path in paths), values)
            self.assertEqual(set(Path(directory).iterdir()), set(paths))

    def test_nested_cleanup_call_and_both_returns_are_pinned(self):
        boot = bytearray(0x8000)
        def put(address, value, width=1):
            offset = address - 0x80010000 + 0x800
            boot[offset:offset + width] = value.to_bytes(width, "little")
        for address, value in ((0x80011E87, 5), (0x80011EE9, 0x82),
                               (0x80011E8A, 0x89), (0x80011E94, 8)):
            put(address, value)
        put(0x80011E88, 0x61, 2)
        source = "".join(f"void func_{a}(CPUState* cpu)\n{{\n    note(123);\n}}\n"
                         for a in prep.RELATIVE_CALL_FUNCTION_SHA)
        dispatch = "".join(dispatch_entry(a, a) for a in prep.RELATIVE_CALL_FUNCTION_SHA)
        hashes = {a: prep.v1.sha(prep.v1.function(source, "func_" + a).encode())
                  for a in prep.RELATIVE_CALL_FUNCTION_SHA}
        with patch.object(prep, "RELATIVE_CALL_FUNCTION_SHA", hashes):
            report = prep.verify_cleanup_call(boot, source, dispatch)
            self.assertEqual(report["commit_cleanup_depth"], 7)
            self.assertEqual(report["outer_pop_depth"], 5)
            for address in (0x80011E87, 0x80011E88, 0x80011EE9, 0x80011E8A, 0x80011E94):
                changed = bytearray(boot);changed[address - 0x80010000 + 0x800] ^= 1
                with self.assertRaisesRegex(ValueError, "call or outer return differs"):
                    prep.verify_cleanup_call(changed, source, dispatch)
            with self.assertRaisesRegex(ValueError, "body differs"):
                prep.verify_cleanup_call(boot, source.replace("note(123)", "note(124)", 1), dispatch)
            with self.assertRaisesRegex(ValueError, "dispatch owner differs"):
                prep.verify_cleanup_call(boot, source, dispatch.replace("func_80069DF0", "func_80069DE0"))

    def test_cli_requires_explicit_private_destination(self):
        arguments = [sys.executable, "-B", str(Path(prep.__file__))]
        for name in ("boot", "shard136", "shard137", "dispatch", "shard122", "shard133"):
            arguments.extend(("--" + name, "nonexistent"))
        result = subprocess.run(arguments, text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Preparation requires --components-root and --output-dir", result.stderr)
        result = subprocess.run(arguments + ["--verify-only", "--output-dir", "nonexistent"],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Verification does not take output/components paths", result.stderr)

    def test_private_preparation_is_exclusive_and_leaves_inputs_unchanged(self):
        # Synthetic files only: exercise the new writer's destination safety,
        # complete four-shard selection and separate bridge source list.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "public"
            private = Path(directory) / "private"
            root.mkdir(); private.mkdir()
            inputs_dir = private / "inputs"; inputs_dir.mkdir()
            inputs = tuple(inputs_dir / str(i) for i in range(6))
            for i, path in enumerate(inputs):
                path.write_text("synthetic input " + str(i))
            before = tuple(path.read_bytes() for path in inputs)
            for name in prep.SOURCES:
                file = root / name; file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("// self-authored test placeholder\n")
            for name in prep.INCLUDES:
                (root / name).mkdir(exist_ok=True)
            proposed = {"shard" + str(n): "// synthetic additive " + str(n)
                        for n in (122, 133, 136, 137)}
            output = private / "new-trial"
            with patch.object(prep, "verify", return_value=({"verification_passed": True}, proposed)):
                result = prep.prepare(*inputs, root, output)
                self.assertTrue(result["generated_source_written"])
                self.assertEqual(tuple(path.read_bytes() for path in inputs), before)
                self.assertEqual(len(list(output.glob("*.c"))), 4)
                cmake = (output / "lethal-trial.cmake").read_text()
                self.assertIn("sfc-owned-lethal-trial/runtime_bridge.cpp", cmake)
                self.assertNotIn("sfc-owned-trial/runtime_bridge.cpp", cmake)
                self.assertEqual(len(prep.SOURCES), 13)
                for name in prep.INCLUDES:
                    self.assertIn('"' + str(root / name) + '"', cmake)
                with self.assertRaisesRegex(ValueError, "Output already exists"):
                    prep.prepare(*inputs, root, output)
                with self.assertRaisesRegex(ValueError, "input directory"):
                    prep.prepare(*inputs, root, inputs_dir / "forbidden")


if __name__ == "__main__":
    unittest.main(verbosity=2)
