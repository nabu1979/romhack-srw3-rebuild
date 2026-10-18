#!/usr/bin/env python3
"""Read-only build checks; no compiler invocation or guest execution."""
import ast, hashlib, importlib.util, json, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'private/sfc-profile-card-arm64-o2-v1'
spec = importlib.util.spec_from_file_location('arm_recipe', Path(__file__).with_name('build_arm64.py'))
recipe = importlib.util.module_from_spec(spec); spec.loader.exec_module(recipe)

class BuildContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = recipe.read(OUT / 'build-plan.json')
        cls.rows = recipe.read(OUT / 'object-map.json')
        cls.validation = recipe.read(OUT / 'build-validation.json')
        cls.abi = recipe.read(OUT / 'abi-validation.json')

    def test_frozen_source_and_inputs(self):
        protected = dict(self.plan['protected_hashes'])
        builder = str(Path(__file__).with_name('build_arm64.py'))
        original_hash = protected.pop(builder)
        current = Path(builder).read_text()
        corrected = '# Private prototype additions; no new license grant.\n# Existing dependency notices and earlier versions retain their own terms.'
        self.assertEqual(current.count(corrected), 1)
        original = current.replace(corrected, '# SPDX-License-Identifier: MIT')
        self.assertEqual(hashlib.sha256(original.encode()).hexdigest(), original_hash)
        # Exact comment-only notice correction; original build evidence retained.
        recipe.verify(protected)
        recipe.verify(self.plan['source_hashes'])
        for row in self.rows:
            self.assertEqual(recipe.sha(row['object']), row['object_sha256'])

    def test_exact_object_delta(self):
        self.assertEqual(len(self.rows), 470)
        self.assertEqual(sum(r['action'] == 'compile' for r in self.rows), 29)
        self.assertEqual(sum(r['action'] == 'reuse' for r in self.rows), 441)
        self.assertEqual(len(self.plan['removed']), 4)
        self.assertEqual(len({r['key'] for r in self.rows}), 470)
        # All shared SFC/scene code is rebuilt against the current headers.
        self.assertTrue(all(r['action'] == 'compile' for r in self.rows
                            if r['key'].startswith(('public/sfc-', 'public/scene1-'))))

    def test_isolated_target_commands(self):
        for command in self.plan['compile_commands']:
            self.assertTrue(command[0].startswith(str(ROOT / 'private/bullseye-toolchain-root/')))
            self.assertIn('--sysroot=' + str(ROOT / 'private/bullseye-target-root'), command)
            self.assertIn('-nostdinc', command)
            self.assertIn('-O2', command)
            self.assertTrue(Path(command[command.index('-o') + 1]).is_relative_to(OUT))
            self.assertFalse(any('PSX_SHA256_FILE_OPENSSL' in p or 'x86_64' in p for p in command))
        self.assertEqual(self.plan['max_parallel_compiles'], 2)
        self.assertFalse(any('x86_64' in p or 'crypto' in p for p in self.plan['link_command']))

    def test_dependency_preflight(self):
        self.assertEqual(len(self.plan['preflight_dependencies']), 29)
        for i in range(29):
            self.assertEqual(recipe.dependencies(OUT / 'objects' / f'delta{i:02}.pre.d'),
                             recipe.dependencies(OUT / 'objects' / f'delta{i:02}.o.d'))

    def test_existing_abi(self):
        self.assertTrue(self.abi['static_version_node_check_passed'])
        self.assertEqual(len(self.abi['closure']), 10)
        self.assertEqual(self.abi['executable']['machine'], 'AArch64')
        expected = {'GLIBC': 'GLIBC_2.29', 'GLIBCXX': 'GLIBCXX_3.4.26', 'CXXABI': 'CXXABI_1.3.9'}
        for name, value in expected.items():
            self.assertEqual(self.abi['closure_numeric_version_floor'][name], value)
        self.assertFalse(self.abi['executable']['rpath'] or self.abi['executable']['runpath'])
        self.assertEqual(recipe.sha(OUT / 'SRW3_UI_Native_Prototype'), self.validation['binary_sha256'])

    def test_independent_staging(self):
        for name in ('assets', 'bios', 'mods', 'psx_execution'):
            self.assertTrue((OUT / name).is_dir())
            self.assertFalse((OUT / name).is_symlink())
        for name in ('game.toml', 'input.ini', 'SRW3_UI_Native_Prototype.execution.json'):
            self.assertEqual(recipe.sha(OUT / name), recipe.sha(recipe.NATIVE / name))

    def test_strip_outputs_preserve_macros(self):
        source = ['gcc', '-DTEST=1', '-O0', '-g', '-MD', '-MF', 'old.d', '-c', 'old.c', '-o', 'old.o']
        self.assertEqual(recipe.clean(source), ['gcc', '-DTEST=1'])
        self.assertEqual(recipe.source_key('/private/example/main.cpp'), 'runtime/src/main.cpp')

if __name__ == '__main__':
    unittest.main(verbosity=2)
