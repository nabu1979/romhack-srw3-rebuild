#!/usr/bin/env python3
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prepare_runtime',HERE/'prepare_runtime.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
ROOT=HERE.parent.parent/'psxrecomp'
class Tests(unittest.TestCase):
    def test_pinned_source_and_order(self):
        outputs=p.prepare(ROOT)
        main=outputs['runtime/src/main.cpp'].decode()
        original=(ROOT/'runtime/src/main.cpp').read_text()
        self.assertEqual(p.sha(original.encode()),p.PINS['runtime/src/main.cpp'])
        self.assertEqual(main.count('#include "srw_visual_skip_runtime_host.inc"'),1)
        body=main[main.index('static NetplayVblankEpilogue sdl_vblank_present_body(void)'):]
        self.assertLess(body.index('sample_pad_into_sio(override);'),body.index('if (srw_visual_skip_host_active())'))
        self.assertLess(body.index('mod_call_frame_hooks();'),body.index('if (srw_visual_skip_host_active())'))
        self.assertLess(body.index('refresh_widescreen_projection();'),body.index('if (srw_visual_skip_host_active())'))
        self.assertLess(body.index('if (srw_visual_skip_host_active())'),body.index('/* Manual fast-forward:'))
        self.assertIn('    render_thread_vblank();',main)
        self.assertIn('discard_output = discard_output || srw_visual_skip_host_active();',main)
        self.assertIn('s_audio_gate == AUDIO_GATE_MUTED || srw_visual_skip_host_active();',main)
        self.assertIn('if (srw_visual_skip_audio_quiet()) { std::memset(stream, 0, (size_t)len); return; }',main)
        self.assertEqual(original.count('psx_mod_set_savestate_blocked'),main.count('psx_mod_set_savestate_blocked'))
        self.assertEqual(original.count('psx_mod_set_rewind_blocked'),main.count('psx_mod_set_rewind_blocked'))
        self.assertEqual(original.count('psx_mod_set_native_vblank_rate'),main.count('psx_mod_set_native_vblank_rate'))
        self.assertEqual(original.count('psx_mod_set_disc_speed'),main.count('psx_mod_set_disc_speed'))
        self.assertEqual(original.count('spu_set_output_gate'),main.count('spu_set_output_gate'))
    def test_capability_never_calls_consuming_getters(self):
        text=(HERE/'runtime_host.inc').read_text()
        for forbidden in ['savestate_input_guard_active(', 'debug_server_get_input_override(',
                          'debug_server_get_input_override_port2(', 'debug_server_get_axis_override(']:
            self.assertNotIn(forbidden,text)
        self.assertIn('g_savestate_input_guard_max_until == 0',text)
        self.assertIn('!debug_server_input_override_pending()',text)
        out=p.prepare(ROOT)
        inserted=(HERE/'debug_input_pending.inc').read_text()
        self.assertEqual(out['runtime/src/debug_server.c'].decode().count(inserted),1)
        self.assertIn('int debug_server_input_override_pending(void);',out['runtime/include/debug_server.h'].decode())
        # The tested body is exactly the one inserted. Reject side-effecting operators/calls.
        body=inserted[inserted.index('{')+1:inserted.index('}')]
        for forbidden in ['=', '++', '--', '(', '[s_input_route_index]']:
            self.assertNotIn(forbidden,body.replace('>=',''))
    def test_all_timeline_invalidations_are_explicit(self):
        main=p.prepare(ROOT)['runtime/src/main.cpp'].decode()
        for signature in ['static void present_session_reset(void) {',
                          'static void shutdown_runtime(void) {',
                          'static void teardown_game_session_keep_lobby(void) {',
                          'extern "C" void psx_frontend_on_savestate_loaded(void) {',
                          'extern "C" void psx_frontend_on_rb_snap_loaded(void) {']:
            self.assertIn(signature+'\n    srw_visual_skip_cancel_host(true);',main)
        h=(HERE/'srw_visual_skip_host.h').read_text()
        self.assertIn('uint64_t srw_visual_skip_host_timeline_serial(void);',h)
    def test_health_checked_without_title_notifications(self):
        main=p.prepare(ROOT)['runtime/src/main.cpp'].decode()
        start=main.index('static void sdl_audio_pump_midframe(void) {')
        body=main[start:main.index('\n}',start)]
        self.assertLess(body.index('srw_visual_skip_check_title_health();'),body.index('srw_visual_skip_host_active()'))
        text=(HERE/'runtime_host.inc').read_text()
        self.assertIn('s_srw_visual_scope.active() && !srw_visual_skip_title_healthy()',text)
        self.assertIn('srw_visual_skip_cancel_host(false);',text)
        self.assertIn('srw_visual_skip_check_capability(void) {\n    srw_visual_skip_check_title_health();',text)
        self.assertIn('!s_srw_visual_scope.can_begin(lease, cap) || !srw_visual_skip_title_healthy()',text)
        self.assertEqual(text.count('s_srw_visual_title_health = callback;'),1)
    def test_missing_and_duplicate_anchors(self):
        original=(ROOT/'runtime/src/main.cpp').read_text()
        for altered in [original.replace('#include <atomic>','//missing'),original+'\n#include <atomic>\n']:
            with self.assertRaises(ValueError):p.patch_main(altered)
    def fixture(self,where):
        for name in p.PINS:
            dest=where/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    def test_source_mutation_refused_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'source';self.fixture(src)
            for name in p.PINS:
                data=(src/name).read_bytes();(src/name).write_bytes(data+b' ')
                out=Path(d)/'out'
                with self.assertRaises(ValueError):p.materialize(src,out,True)
                self.assertFalse(out.exists());(src/name).write_bytes(data)
    def test_private_overlay_and_no_inplace(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'source';self.fixture(src)
            out=Path(d)/'new-output';m=p.materialize(src,out,True)
            for name,h in m['outputs'].items():self.assertEqual(p.sha((out/name).read_bytes()),h)
            for name,h in p.PINS.items():self.assertEqual(p.sha((src/name).read_bytes()),h)
            with self.assertRaises(ValueError):p.materialize(src,out,True)
            with self.assertRaises(ValueError):p.materialize(src,src,True)
            with self.assertRaises(ValueError):p.materialize(src,src/'nested',True)
    def test_patch_contains_no_guest_writes_or_new_logging(self):
        text=(HERE/'runtime_host.inc').read_text()
        for forbidden in ['cpu->','psx_write','psx_host_write','psx_mod_call_guest','std::printf','std::puts','debug_server_log']:
            self.assertNotIn(forbidden,text)
        self.assertNotIn('psx_mod_set_savestate_blocked',text)
        self.assertNotIn('psx_mod_set_rewind_blocked',text)
        self.assertEqual(text.count('std::fprintf('),1)
        self.assertIn('PSX_SRW_VISUAL_SCOPE_AUDIT',text)
        self.assertIn('value && std::strcmp(value, "1") == 0',text)
        self.assertIn('begin=%llu normal_end=%llu cancel=%llu',text)
if __name__=='__main__':unittest.main()
