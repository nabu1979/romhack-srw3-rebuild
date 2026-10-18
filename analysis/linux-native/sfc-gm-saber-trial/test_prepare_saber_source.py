#!/usr/bin/env python3
"""Pure synthetic saber preparation regressions; no game data or game execution."""
from collections import Counter
from contextlib import ExitStack, contextmanager
import importlib.util
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
import prepare_saber_source as prep


# Reuse only the self-authored test grammar. Import does not run either frozen
# test suite and creates no bytecode or generated game files.
with patch.dict(sys.modules, {"prepare_lethal_source": prep.v4}):
    fixture_path = Path(prep.v4.__file__).with_name("test_prepare_lethal_source.py")
    spec = importlib.util.spec_from_file_location("_srw_saber_synthetic_grammar", fixture_path)
    fixture = importlib.util.module_from_spec(spec)
    exec(compile(fixture_path.read_bytes(), str(fixture_path), "exec"), fixture.__dict__)


class SpliceRegressions(unittest.TestCase):
    def setUp(self):
        self.a, self.b = fixture.fixture.synthetic_sources()
        self.c, self.d, _ = fixture.synthetic_cleanup()

    def test_frozen_preparers_are_pinned_and_unchanged(self):
        paths = tuple(Path(module.__file__) for module in (prep.v4, prep.v1))
        before = tuple(path.read_bytes() for path in paths)
        self.assertEqual(tuple(prep.v1.sha(value) for value in before),
                         (prep.REVIEWED_PREPARER_SHA256, prep.REVIEWED_V1_SHA256))
        prep.patch_sources(self.a, self.b)
        prep.patch_cleanup_sources(self.c, self.d)
        self.assertEqual(tuple(path.read_bytes() for path in paths), before)
        for constant in ("REVIEWED_PREPARER_SHA256", "REVIEWED_V1_SHA256"):
            with self.subTest(constant=constant), patch.object(prep, constant, "0" * 64):
                with self.assertRaisesRegex(ValueError, "Frozen reviewed preparer identity differs"):
                    prep._load_reviewed()

    def test_exact_eleven_distinct_saber_hooks_without_old_symbols(self):
        result = (*prep.patch_sources(self.a, self.b), *prep.patch_cleanup_sources(self.c, self.d))
        hooks = Counter(re.findall(r"\bsrw_sfc_\w+", "".join(result)))
        self.assertEqual(hooks, Counter({"srw_sfc_saber_" + name: 2 for name in prep.HOOKS}))
        self.assertEqual(len(hooks), 11)
        for text in result:
            self.assertNotIn("srw_sfc_owned_", text)
            self.assertNotIn("srw_sfc_lethal_", text)
        self.assertIn("extern int srw_sfc_saber_commit_finish(CPUState*, unsigned);", result[1])
        self.assertIn("extern int srw_sfc_saber_vm_decode_finish(CPUState*);", result[2])
        self.assertNotIn("srw_sfc_saber_vm_decode_finish(CPUState*, unsigned)", result[2])

    def test_exact_original_byte_and_store_roundtrip(self):
        originals = dict(zip(("shard136", "shard137", "shard122", "shard133"),
                             (self.a, self.b, self.c, self.d)))
        proposed = dict(zip(originals, (*prep.patch_sources(self.a, self.b),
                                        *prep.patch_cleanup_sources(self.c, self.d))))
        for name, original in originals.items():
            with self.subTest(shard=name):
                self.assertEqual(prep.v1.stores(original), prep.v1.stores(proposed[name]))
                restored = proposed[name]
                for span in prep._reviewed_additions()[name]:
                    added = prep._saber_addition(span)
                    self.assertEqual(restored.count(added), 1)
                    self.assertNotIn("cpu->write_", added)
                    self.assertNotIn("cpu->gpr[", added)
                    self.assertNotIn("psx_cyc_step", added)
                    restored = restored.replace(added, "", 1)
                self.assertEqual(restored.encode(), original.encode())
        self.assertEqual(prep.v1.function(self.b, "untouched_alias"),
                         prep.v1.function(proposed["shard137"], "untouched_alias"))

    def test_patched_and_unknown_hook_inputs_are_rejected(self):
        for patcher in (prep.patch_sources, prep.v4.patch_sources, prep.v1.patch_sources):
            with self.subTest(patcher=patcher.__module__):
                with self.assertRaisesRegex(ValueError, "already patched"):
                    prep.patch_sources(*patcher(self.a, self.b))
        for patcher in (prep.patch_cleanup_sources, prep.v4.patch_cleanup_sources):
            with self.assertRaisesRegex(ValueError, "already patched"):
                prep.patch_cleanup_sources(*patcher(self.c, self.d))
        for prefix in ("srw_sfc_reference_", "srw_sfc_unknown_", "srw_sfc_owned_",
                       "srw_sfc_lethal_", "srw_sfc_saber_"):
            with self.subTest(prefix=prefix):
                with self.assertRaisesRegex(ValueError, "unknown SFC hooks"):
                    prep.patch_sources(self.a + "/* " + prefix + "admit */\n", self.b)
                with self.assertRaisesRegex(ValueError, "unknown SFC hooks"):
                    prep.patch_cleanup_sources(self.c, self.d + prefix + "finish\n")

    def test_missing_and_duplicate_six_site_anchors_reject(self):
        anchor = prep.v1.slice_anchor("8009426C", 33)
        for bad in (self.a.replace(anchor, ""), self.a + anchor):
            with self.assertRaisesRegex(ValueError, "admission slice"):
                prep.patch_sources(bad, self.b)
        for anchor, label in ((prep.v1.COMMIT_RETURN, "commit final return"),
                              (prep.v1.slice_anchor("80095194", 12), "publish slice")):
            for bad in (self.b.replace(anchor, ""), self.b.replace(anchor, anchor * 2)):
                with self.subTest(label=label), self.assertRaisesRegex(ValueError, label):
                    prep.patch_sources(self.a, bad)

    def test_missing_and_duplicate_cleanup_anchors_reject(self):
        for anchor, label in ((prep.v4.DECODE_RETURN, "VM decoded return"),
                              (prep.v4._return_anchor("80069F48"), "cleanup_pop return")):
            for bad in (self.c.replace(anchor, ""), self.c.replace(anchor, anchor * 2)):
                with self.subTest(label=label), self.assertRaisesRegex(ValueError, label):
                    prep.patch_cleanup_sources(bad, self.d)
        anchor = prep.v4._return_anchor("8008C3C8")
        for bad in (self.d.replace(anchor, ""), self.d.replace(anchor, anchor * 2)):
            with self.assertRaisesRegex(ValueError, "cleanup_scan return"):
                prep.patch_cleanup_sources(self.c, bad)

    def test_extra_modified_or_duplicate_reviewed_addition_rejects(self):
        proposed = prep.v4.patch_sources(self.a, self.b)[0]
        spans = prep._reviewed_additions()["shard136"]
        for bad in (proposed + "/* unreviewed alteration */\n", proposed.replace("note(1)", "note(999)")):
            with self.assertRaisesRegex(ValueError, "changed original bytes"):
                prep._rename_additions(self.a, bad, spans)
        with self.assertRaisesRegex(ValueError, "ambiguous reviewed addition"):
            prep._rename_additions(self.a, proposed + spans[1], spans)
        with patch.object(prep.v4, "patch_sources", return_value=(proposed + "/* extra */", self.b)):
            with self.assertRaisesRegex(ValueError, "changed original bytes"):
                prep.patch_sources(self.a, self.b)

    def test_hook_inventory_rejects_unknown_missing_and_duplicate(self):
        proposed = prep.patch_sources(self.a, self.b)
        for bad in ((*proposed, "srw_sfc_saber_unknown"),
                    (proposed[0].replace("srw_sfc_saber_admit", "missing", 1), proposed[1]),
                    (*proposed, "srw_sfc_saber_admit")):
            with self.assertRaisesRegex(ValueError, "Unexpected, missing or duplicate"):
                prep._verify_hook_set(bad, prep.HOOKS[:6])

    def test_commit_and_cleanup_return_order_is_preserved(self):
        _, b = prep.patch_sources(self.a, self.b)
        body = prep.v1.function(b, "func_800957A8")
        tail = body[body.index("block_80095D30:"):]
        parts = ("cpu->write_word(11, 102);", "cpu->gpr[31] = cpu->saved[31];",
                 "unsigned _jt_80095DA4", "note(42)", "psx_cyc_bb_defer_flush();",
                 "srw_sfc_saber_commit_finish(cpu, _jt_80095DA4)", prep.v1.COMMIT_RETURN)
        self.assertEqual([tail.index(part) for part in parts], sorted(tail.index(part) for part in parts))
        c, d = prep.patch_cleanup_sources(self.c, self.d)
        for source, owner, count, ret, hook in (
            (c, "80069F18", 14, "80069F48", "cleanup_pop"),
            (d, "8008C2D8", 4, "8008C3C8", "cleanup_scan"),
        ):
            body = prep.v1.function(source, "func_" + owner)
            parts = (prep.v1.slice_anchor(owner, count), "srw_sfc_saber_" + hook + "_enter(cpu)",
                     "note(90)", "cpu->write_word", "unsigned _jt_" + ret, "note(92)",
                     "psx_cyc_bb_defer_flush();", "srw_sfc_saber_" + hook + "_finish(cpu, _jt_" + ret + ")",
                     prep.v4._return_anchor(ret))
            self.assertEqual([body.index(part) for part in parts], sorted(body.index(part) for part in parts))
        body = prep.v1.function(c, "func_80069D38")
        parts = ("write_word(20", "write_word(24", "note(93)", "psx_cyc_bb_defer_flush();",
                 "srw_sfc_saber_vm_decode_finish(cpu)", prep.v4.DECODE_RETURN)
        self.assertEqual([body.index(part) for part in parts], sorted(body.index(part) for part in parts))

    def test_build_guards_preserve_overlay_cosim_pgxp_rejections(self):
        command = ["cc", "-E", "-x", "c"]
        for flags in ([], ["-DPSX_PGXP=0"]):
            self.assertEqual(subprocess.run(command + flags + ["-"], input=prep.BUILD_GUARD,
                                            text=True, capture_output=True).returncode, 0)
        for flag in ("PSX_OVERLAY_DLL_BUILD=0", "PSX_HAS_OVERLAY_DISPATCH=0",
                     "PSX_HAS_OVERLAY_DISPATCH=1", "PSX_COSIM=0", "PSX_PGXP=1"):
            with self.subTest(flag=flag):
                result = subprocess.run(command + ["-D" + flag, "-"], input=prep.BUILD_GUARD,
                                        text=True, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("SFC saber trial requires static native", result.stderr)


class VerificationRegressions(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.root = self.directory / "public"
        self.private = self.directory / "private"
        self.inputs_dir = self.private / "inputs"
        self.root.mkdir()
        self.inputs_dir.mkdir(parents=True)
        a, b = fixture.fixture.synthetic_sources()
        kill, kill_dispatch = fixture.synthetic_kill()
        c, d, cleanup_dispatch = fixture.synthetic_cleanup()
        relative_source = "".join(f"void func_{site}(CPUState* cpu)\n{{\n    note(123);\n}}\n"
                                  for site in prep.v4.RELATIVE_CALL_FUNCTION_SHA)
        c += relative_source
        dispatch = kill_dispatch + cleanup_dispatch
        dispatch += "".join(fixture.dispatch_entry(site, site) for site in prep.v4.RELATIVE_CALL_FUNCTION_SHA)
        boot = bytearray(0x8000)
        for address, value, width in ((0x80011E87, 5, 1), (0x80011E88, 0x61, 2),
                                      (0x80011EE9, 0x82, 1), (0x80011E8A, 0x89, 1),
                                      (0x80011E94, 8, 1)):
            offset = address - 0x80010000 + 0x800
            boot[offset:offset + width] = value.to_bytes(width, "little")
        self.values = (bytes(boot), a.encode(), (b + kill).encode(), dispatch.encode(), c.encode(), d.encode())
        self.paths = tuple(self.inputs_dir / str(i) for i in range(6))
        for path, value in zip(self.paths, self.values):
            path.write_bytes(value)
        self.kill = kill
        self.cleanup_hashes = {site: prep.v1.sha(prep.v1.function(source, "func_" + site).encode())
                               for site, source in (("8008C2D8", d), ("80069F18", c), ("80069D38", c))}
        self.relative_hashes = {site: prep.v1.sha(prep.v1.function(c, "func_" + site).encode())
                                for site in prep.v4.RELATIVE_CALL_FUNCTION_SHA}

    @contextmanager
    def synthetic_pins(self):
        # The six-site synthetic fixture is intentionally not a reconstruction
        # of the production instruction bodies. All remaining closure/body/
        # dispatch/relative-call checks run against self-authored pinned bytes.
        with ExitStack() as stack:
            stack.enter_context(patch.multiple(prep.v1,
                BOOT_SHA=prep.v1.sha(self.values[0]), SHARD136_SHA=prep.v1.sha(self.values[1]),
                SHARD137_SHA=prep.v1.sha(self.values[2]), DISPATCH_SHA=prep.v1.sha(self.values[3])))
            stack.enter_context(patch.multiple(prep.v4,
                SHARD122_SHA=prep.v1.sha(self.values[4]), SHARD133_SHA=prep.v1.sha(self.values[5]),
                KILL_FUNCTION_SHA=prep.v1.sha(self.kill.encode()), CLEANUP_FUNCTION_SHA=self.cleanup_hashes,
                RELATIVE_CALL_FUNCTION_SHA=self.relative_hashes))
            six = stack.enter_context(patch.object(prep.v1, "verify_structure"))
            yield six

    def components(self):
        for name in prep.SOURCES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("// Self-authored synthetic component placeholder.\n")
        for name in prep.INCLUDES:
            (self.root / name).mkdir(exist_ok=True)

    def test_verify_only_is_pure_and_reuses_full_closure(self):
        entries = set(self.directory.rglob("*"))
        with self.synthetic_pins() as six:
            report, proposed = prep.verify(*self.paths)
            six.assert_called_once_with(self.values[1].decode(), self.values[2].decode(), self.values[3].decode())
        self.assertEqual(report["profile"], "fixed_pair_gm_saber_counter_v1")
        self.assertEqual(report["runtime_profiles"], [prep.PROFILE])
        self.assertEqual(report["hook_prefix"], "srw_sfc_saber_")
        self.assertEqual(report["runtime_option"],
                         {"name": "SRW_SFC_GM_SABER_TRIAL", "value": prep.PROFILE})
        self.assertEqual(report["optional_host_outcome_audit"],
                         {"name": "SRW_SFC_SABER_OUTCOME_AUDIT", "value": "1"})
        self.assertEqual(report["host_translation_units"], 14)
        self.assertEqual(report["component_sources"], list(prep.SOURCES))
        self.assertEqual(report["component_include_directories"], list(prep.INCLUDES))
        self.assertEqual(report["reviewed_preparer_sha256"], prep.REVIEWED_PREPARER_SHA256)
        self.assertEqual(len(report["semantic_sites"]), 11)
        self.assertEqual(report["kill_helper"]["helper_dispatch_sites_verified"], 36)
        self.assertEqual(report["cleanup"]["source_splice_sites"], 5)
        self.assertEqual(report["cleanup"]["relative_call_and_two_returns"]["outer_pop_depth"], 5)
        self.assertFalse(report["runtime_connection_ready"])
        self.assertFalse(report["generated_source_written"])
        self.assertFalse(report["game_execution"])
        self.assertTrue(report["all_original_bytes_retained"])
        self.assertTrue(report["input_unchanged"])
        self.assertEqual(set(proposed), {"shard122", "shard133", "shard136", "shard137"})
        self.assertEqual(tuple(path.read_bytes() for path in self.paths), self.values)
        self.assertEqual(set(self.directory.rglob("*")), entries)
        for name, value in proposed.items():
            self.assertEqual(report["proposed_shard_sha256"][name], prep.v1.sha(value.encode()))

    def test_unpinned_input_is_rejected_without_output(self):
        for index in range(6):
            with self.subTest(index=index), self.synthetic_pins():
                self.paths[index].write_bytes(self.values[index] + b"unknown")
                try:
                    with self.assertRaisesRegex(ValueError, "Input identity differs"):
                        prep.verify(*self.paths)
                finally:
                    self.paths[index].write_bytes(self.values[index])
        self.assertEqual(set(self.private.iterdir()), {self.inputs_dir})

    def test_unmodified_production_pins_reject_synthetic_inputs(self):
        with self.assertRaisesRegex(ValueError, "Input identity differs: BOOT"):
            prep.verify(*self.paths)

    def test_kill_and_cleanup_dispatch_duplicates_and_unknown_owners_reject(self):
        for bad in (self.values[3].decode() + fixture.dispatch_entry("80095DAC", "80000000"),
                    self.values[3].decode() + fixture.dispatch_entry("80069F18", "80069F18"),
                    self.values[3].decode().replace("func_80069AD4", "func_80000000")):
            with self.subTest(dispatch=bad[-80:]), self.synthetic_pins():
                with patch.object(prep.v1, "DISPATCH_SHA", prep.v1.sha(bad.encode())):
                    self.paths[3].write_text(bad)
                    try:
                        with self.assertRaisesRegex(ValueError, "dispatch owner differs"):
                            prep.verify(*self.paths)
                    finally:
                        self.paths[3].write_bytes(self.values[3])

    def test_unknown_or_old_profile_fails_before_input_reads(self):
        for value in ("", "fixed_pair_gm_saber_counter_v2", prep.v4.PROFILE, prep.v4.CONTINUATION_PROFILE):
            with self.subTest(profile=value):
                with self.assertRaisesRegex(ValueError, "Unknown saber profile"):
                    prep.verify(*(["nonexistent"] * 6), profile=value)
                with self.assertRaisesRegex(ValueError, "Unknown saber profile"):
                    prep.prepare(*(["nonexistent"] * 6), self.root, self.private / "new", profile=value)

    def test_private_prepare_creates_only_four_shards_fragment_manifest(self):
        self.components()
        output = self.private / "new-saber"
        with self.synthetic_pins():
            report = prep.prepare(*self.paths, self.root, output)
        self.assertEqual({path.name for path in output.iterdir()},
                         {"SLPS_025.30_full_" + str(number) + ".c" for number in (122, 133, 136, 137)} |
                         {"saber-trial.cmake", "manifest.json"})
        self.assertEqual(tuple(path.read_bytes() for path in self.paths), self.values)
        self.assertTrue(report["generated_source_written"])
        self.assertTrue(report["private_game_derived_output"])
        self.assertFalse(report["game_execution"])
        self.assertEqual(json.loads((output / "manifest.json").read_text()), report)
        self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o700)
        self.assertTrue(all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in output.iterdir()))
        self.assertFalse(list(self.root.rglob("*.c")))
        for path in output.glob("*.c"):
            self.assertIn("srw_sfc_saber_", path.read_text())
            self.assertNotIn("srw_sfc_lethal_", path.read_text())
        with self.assertRaisesRegex(ValueError, "Output already exists"):
            prep.prepare(*self.paths, self.root, output)

    def test_source_and_include_lists_are_separate_and_complete(self):
        self.components()
        cmake = prep.cmake_fragment(self.root)
        self.assertEqual(len(prep.SOURCES), 14)
        self.assertEqual(len(prep.INCLUDES), 10)
        self.assertEqual(len(set(prep.SOURCES)), 14)
        self.assertIn("sfc-gm-saber-trial/saber_source.cpp", prep.SOURCES)
        self.assertIn("sfc-gm-saber-trial/saber_packet_contract.cpp", prep.SOURCES)
        self.assertNotIn("sfc-lethal-contract/sfc_lethal_contract.cpp", prep.SOURCES)
        self.assertIn("sfc-gm-saber-trial", prep.INCLUDES)
        self.assertNotIn("sfc-owned-lethal-trial", cmake)
        self.assertNotIn("sfc-owned-trial", cmake)
        source_section, include_section = cmake.split("target_include_directories", 1)
        self.assertEqual(source_section.count('.cpp"'), 14)
        for name in prep.SOURCES:
            self.assertEqual(source_section.count('"' + str(self.root / name) + '"'), 1)
        for name in prep.INCLUDES:
            self.assertEqual(include_section.count('"' + str(self.root / name) + '"'), 1)

    def test_missing_component_or_include_is_rejected(self):
        self.components()
        path = self.root / "sfc-gm-saber-trial/saber_source.cpp"
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing component"):
            prep.cmake_fragment(self.root)
        path.write_text("// Synthetic placeholder.\n")
        with patch.object(prep, "INCLUDES", (*prep.INCLUDES, "missing-include")):
            with self.assertRaisesRegex(ValueError, "Missing include directory"):
                prep.cmake_fragment(self.root)

    def test_invalid_private_destinations_reject_before_verification(self):
        self.components()
        existing = self.private / "existing"
        existing.mkdir()
        symlink = self.private / "link"
        symlink.symlink_to(self.private / "does-not-exist")
        cases = ((existing, "Output already exists"), (symlink, "Output already exists"),
                 (self.root / "generated", "below the private root"),
                 (self.directory / "outside", "below the private root"),
                 (self.inputs_dir / "generated", "input directory"),
                 (self.private / "absent-parent" / "generated", "parent must already exist"))
        for destination, message in cases:
            with self.subTest(destination=destination), patch.object(prep, "verify") as verifier:
                with self.assertRaisesRegex(ValueError, message):
                    prep.prepare(*self.paths, self.root, destination)
                verifier.assert_not_called()

    def test_invalid_source_rejects_before_creating_output(self):
        self.components()
        output = self.private / "new-saber"
        with self.assertRaisesRegex(ValueError, "Input identity differs"):
            prep.prepare(*self.paths, self.root, output)
        self.assertFalse(output.exists())
        self.assertEqual(tuple(path.read_bytes() for path in self.paths), self.values)

    def test_cli_requires_explicit_destination_and_exact_profile(self):
        args = [sys.executable, "-B", str(Path(prep.__file__))]
        for name in ("boot", "shard136", "shard137", "dispatch", "shard122", "shard133"):
            args.extend(("--" + name, "nonexistent"))
        for extra, message in (([], "Preparation requires --components-root and --output-dir"),
                               (["--verify-only", "--output-dir", "unused"], "Verification does not take"),
                               (["--verify-only", "--components-root", "unused"], "Verification does not take"),
                               (["--profile", prep.v4.CONTINUATION_PROFILE], "Unknown saber profile")):
            with self.subTest(extra=extra):
                result = subprocess.run(args + extra, text=True, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
