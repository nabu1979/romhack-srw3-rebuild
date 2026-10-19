#!/usr/bin/env python3
"""Host-only source contract and build-list tests. No additional license grant."""
from pathlib import Path
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('profile_recovery', HERE/'prepare.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
BUILD = p.ROOT/'private/profile-recovery-v1/host-tests'
BUILD.mkdir(parents=True, exist_ok=True)
INCLUDE = '#include "visual_cpu_profile.h" /* SRW host CPU profile */\n'


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out, cls.meta = p.compose()

    def unwrap(self, text, signature, body_signature):
        start = text.index(body_signature+';\n')
        end = text.index(body_signature+' {\n', start)+len(body_signature+' {\n')
        return text[:start]+signature+' {\n'+text[end:]

    def test_exact_original_bodies(self):
        for name in ['gpu.c', 'spu.c', 'cdrom.c', 'timers.c']:
            text = self.out['runtime/'+name].decode()
            self.assertTrue(text.startswith(INCLUDE))
            text = text[len(INCLUDE):]
            if name in ['gpu.c', 'spu.c']:
                category = 'GPU' if name == 'gpu.c' else 'SPU'
                text = text.replace('    const uint64_t srw_profile_ticket = srw_visual_profile_active ?\n        srw_visual_profile_enter(SRW_PROFILE_'+category+') : 0;\n', '')
                text = text.replace('    if (srw_profile_ticket) srw_visual_profile_leave(srw_profile_ticket);\n', '')
                text = text.replace('    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_GPUSTAT_READ);\n', '')
            elif name == 'cdrom.c':
                text = self.unwrap(text, 'void cdrom_advance(uint32_t cycles)', 'static void srw_profile_cdrom_advance_body(uint32_t cycles)')
            else:
                text = text.replace('    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_TIMER_READ);\n', '')
            self.assertEqual(text, (p.SOURCE/'runtime/src'/name).read_text(), name)

    def test_exact_recovered_host_bodies(self):
        text = self.out['runtime/main.cpp'].decode()
        self.assertTrue(text.startswith(INCLUDE))
        text = self.unwrap(text[len(INCLUDE):], 'static void sdl_audio_pump(bool discard_output = false)', 'static void srw_profile_audio_pump_body(bool discard_output)')
        self.assertEqual(text, (p.BASELINE/'runtime/main.cpp').read_text())
        text = self.out['runtime/srw_visual_skip_runtime_host.inc'].decode()
        text = text.replace('        if (!value) srw_visual_profile_boundary(0);\n', '').replace('        if (value) srw_visual_profile_boundary(1);\n', '')
        self.assertEqual(text, (p.BASELINE/'runtime/srw_visual_skip_runtime_host.inc').read_text())

    def test_materialized_and_retained_sources(self):
        self.assertEqual(len(self.out), 39)
        for name, data in self.out.items():
            self.assertEqual(data, (p.ROOT/'private/profile-recovery-v1'/name).read_bytes())
            self.assertEqual(p.sha(data), self.meta['outputs'][name])
        for name in json.loads((p.BASELINE/'manifest.json').read_text())['outputs']:
            if name not in self.meta['changed_from_baseline']:
                self.assertEqual(self.out[name], (p.BASELINE/name).read_bytes())
        self.assertFalse(self.meta['historical_coordinator_reproduced'])
        self.assertFalse(self.meta['new_guest_reads'])
        self.assertFalse(self.meta['phase_sampler_or_query_added'])

    def test_bad_pins_and_anchors_fail(self):
        old = p.PINS_SHA
        try:
            p.PINS_SHA = '0'*64
            with self.assertRaisesRegex(ValueError, 'manifest identity'):
                p.compose()
        finally:
            p.PINS_SHA = old
        with self.assertRaises(ValueError):
            p.once('', 'missing', 'replacement')
        with self.assertRaises(ValueError):
            p.once('xx', 'x', 'replacement')

    def test_output_safety(self):
        for bad in [p.ROOT/'private/profile-recovery-v1', p.BASELINE/'new-profile', p.SOURCE/'new-profile', HERE/'invalid-output', p.ROOT/'private/project/new-profile']:
            with self.assertRaises(ValueError):
                p.materialize(bad)
            if bad.name in {'new-profile', 'invalid-output'}:
                self.assertFalse(bad.exists())

    def test_authored_interface_is_host_only(self):
        authored = (p.SAVED/'visual_cpu_profile.cpp').read_text()+(p.SAVED/'profile_core.h').read_text()
        for banned in ['CPUState', 'psx_read_', 'psx_write_', 'memory_get_ram', 'debug_guest', 'psx_dispatch', 'printf("%p', 'phase_profile']:
            self.assertNotIn(banned, authored)
        self.assertIn('Entry stack_[32]', authored)
        self.assertIn('max-value', authored)

    def test_cmake_replacement_preserves_source_properties(self):
        with tempfile.TemporaryDirectory(dir=BUILD) as temporary:
            temp = Path(temporary)
            profile = p.ROOT/'private/profile-recovery-v1'
            original = [p.BASELINE/'runtime/main.cpp']+[p.SOURCE/'runtime/src'/name for name in ['gpu.c', 'spu.c', 'cdrom.c', 'timers.c']]
            cmake = 'cmake_minimum_required(VERSION 3.20)\nproject(profile_contract LANGUAGES C CXX)\n'
            cmake += f'set(SRW_WAIT_RECOVERY "{p.BASELINE}")\nset(SRW_PROFILE_RECOVERY "{profile}")\nset(PSXRECOMP_ROOT "{p.SOURCE}")\n'
            cmake += 'add_library(SRW3_UI_Native_Prototype OBJECT\n'+''.join(f' "{x}"\n' for x in original)+')\n'
            cmake += f'set_source_files_properties("{original[0]}" PROPERTIES COMPILE_DEFINITIONS "RECOVERED_MAIN=1;GL_BRANCH=0" COMPILE_OPTIONS "-O2;-fno-strict-aliasing" COMPILE_FLAGS "-fwrapv" INCLUDE_DIRECTORIES "{temp}/original-include")\n'
            cmake += f'include("{HERE}/profile-target.cmake")\n'
            cmake += 'get_target_property(actual SRW3_UI_Native_Prototype SOURCES)\nlist(LENGTH actual count)\nif(NOT count EQUAL 6)\n message(FATAL_ERROR "source count")\nendif()\n'
            for prop, expected in [('COMPILE_DEFINITIONS', 'RECOVERED_MAIN=1;GL_BRANCH=0'), ('COMPILE_OPTIONS', '-O2;-fno-strict-aliasing'), ('COMPILE_FLAGS', '-fwrapv')]:
                cmake += f'get_source_file_property(value "{profile}/runtime/main.cpp" {prop})\nif(NOT value STREQUAL "{expected}")\n message(FATAL_ERROR "property {prop}")\nendif()\n'
            cmake += f'get_source_file_property(value "{profile}/runtime/main.cpp" INCLUDE_DIRECTORIES)\nif(NOT value MATCHES "original-include")\n message(FATAL_ERROR "lost source includes")\nendif()\n'
            (temp/'CMakeLists.txt').write_text(cmake)
            cmake_bin = str(p.ROOT/'dependencies/sysroot/usr/bin/cmake')
            cmake_env = {**os.environ, 'LD_LIBRARY_PATH': str(p.ROOT/'dependencies/sysroot/usr/lib/x86_64-linux-gnu')}
            good = subprocess.run([cmake_bin, '-S', str(temp), '-B', str(temp/'valid')], env=cmake_env, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stdout+good.stderr)
            (temp/'CMakeLists.txt').write_text(cmake.replace('add_library(SRW3_UI_Native_Prototype OBJECT\n', f'add_library(SRW3_UI_Native_Prototype OBJECT\n "{original[0]}"\n'))
            bad = subprocess.run([cmake_bin, '-S', str(temp), '-B', str(temp/'duplicate')], env=cmake_env, capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn('Expected exactly one baseline source', bad.stdout+bad.stderr)


if __name__ == '__main__':
    unittest.main()
