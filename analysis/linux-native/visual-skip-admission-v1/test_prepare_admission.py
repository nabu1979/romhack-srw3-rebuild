#!/usr/bin/env python3
import importlib.util, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prepare_admission',HERE/'prepare_admission.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
BASE=HERE.parent.parent
SOURCE=BASE/'private/psxrecomp-bullseye';BOOT=BASE/'private/project/disc/SLPS_025.30';GENERATED=BASE/'private/project/generated'

def fixtures():
    build=HERE/'.build';build.mkdir(exist_ok=True)
    original=(HERE.parent/'visual-skip-runtime-v4/runtime_host.inc').read_text()
    start=original.index('static srw3::visual_skip::Capability srw_visual_skip_capability(void) {')
    end=original.index('extern "C" int srw_visual_skip_host_begin',start)
    reference=original[start:end].replace('srw_visual_skip_capability(void)','reference_capability(void)')
    (build/'reference_capability.inc').write_text(reference)
    (build/'runtime_host.inc').write_bytes(p.patch_host(original.encode()))
    test=(HERE.parent/'visual-skip-runtime-v4/test_runtime_host.cpp').read_text()
    test=test.replace('static int fake_window, fake_renderer, fake_texture;','static std::vector<int> capability_calls;\nstatic int fake_window, fake_renderer, fake_texture;')
    for i,name in enumerate(['audio_legacy_mode','gr_backend','psx_rewind_is_open','psx_host_pause_depth','psx_host_ui_capture_active','psx_openxr_session_active','psx_netplay_active','psx_netplay_is_resimulating','psx_selfcheck_resim_active','psx_selfcheck_input_locked','host_hotkey_input_focused','SDL_GetModState','debug_server_turbo_enabled','debug_server_input_override_pending']):
        anchor=name+'(){';assert test.count(anchor)==1
        test=test.replace(anchor,anchor+'capability_calls.push_back('+str(i)+');')
    test=test.replace('#include "runtime_host.inc"','#include "runtime_host.inc"\n#include "reference_capability.inc"')
    test=test.replace('int main(){', (HERE/'test_admission.inc').read_text()+'\nint main(){')
    test=test.replace('drc_test();host_test();','drc_test();admission_test();host_test();')
    test=test.replace('audit_test();rab_free','audit_test();admission_final_test();rab_free')
    (build/'test_runtime_host.cpp').write_text(test)

class Tests(unittest.TestCase):
    def test_only_host_include_changes(self):
        old=p.wait.prepare(SOURCE,BOOT,GENERATED);new=p.prepare(SOURCE,BOOT,GENERATED)
        self.assertEqual(set(old),set(new))
        self.assertEqual([name for name in old if old[name]!=new[name]],['runtime/src/srw_visual_skip_runtime_host.inc'])
        host=new['runtime/src/srw_visual_skip_runtime_host.inc'].decode()
        self.assertEqual(host.count('debug_server_input_override_pending()'),1)
        self.assertNotIn('debug_server_get_input_override(',host)
        self.assertNotIn('savestate_input_guard_active()',host)
        self.assertEqual(host.count('srw_visual_wait_boundary('),2)
    def test_absent_private_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);out=root/'new'
            m=p.materialize(SOURCE,BOOT,GENERATED,out,root,True)
            for name,digest in m['outputs'].items():self.assertEqual(p.sha((out/name).read_bytes()),digest)
            with self.assertRaises(ValueError):p.materialize(SOURCE,BOOT,GENERATED,out,root,True)
            with self.assertRaises(ValueError):p.materialize(SOURCE,BOOT,GENERATED,root/'outside',root/'child',True)
    def test_original_hash_failure_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);bad=root/'boot';bad.write_bytes(b'not pinned')
            with self.assertRaises(ValueError):p.materialize(SOURCE,bad,GENERATED,root/'new',root,True)
            self.assertFalse((root/'new').exists())
    def test_guard_expression_preserved(self):
        original=(HERE.parent/'visual-skip-runtime-v4/runtime_host.inc').read_text()
        start=original.index('    c.input_supported = sdl_window');end=original.index('    c.render_thread =',start)
        old=original[start:end].split('=',1)[1].strip().removesuffix(';')
        import re
        part=(HERE/'input_capability.inc').read_text()
        terms=re.findall(r'^        SRW_INPUT_REQUIRE\((.*), [a-z_]+\)$',part,re.M)
        actual=' && '.join('('+x+')' if ' || ' in x else x for x in terms)
        normalize=lambda s:re.sub(r'\s+','',s)
        self.assertEqual(normalize(old),normalize(actual))
if __name__=='__main__':fixtures();unittest.main()
