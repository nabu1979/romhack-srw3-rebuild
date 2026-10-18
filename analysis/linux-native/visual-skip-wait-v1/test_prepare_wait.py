#!/usr/bin/env python3
import importlib.util, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('wait_prepare',HERE/'prepare_wait.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
BASE=HERE.parent.parent
SOURCE=BASE/'private/psxrecomp-bullseye'
BOOT=BASE/'private/project/disc/SLPS_025.30'
GENERATED=BASE/'private/project/generated'
class Tests(unittest.TestCase):
    def test_exact_source_and_preservation(self):
        out=p.prepare(SOURCE,BOOT,GENERATED)
        irq=out['runtime/src/interrupts.c'].decode()
        original=(SOURCE/'runtime/src/interrupts.c').read_text()
        restored=irq.replace('#include "wait_runtime.h"\n','').replace((HERE/'interrupt_seam.inc').read_text(),'')
        restored=restored.replace('    if (g_psx_guest_time_frozen && g_srw_visual_wait_active) srw_visual_wait_reset();\n','')
        self.assertEqual(restored,original)
        cyc=out['runtime/src/psx_cycles.c'].decode()
        self.assertEqual(cyc.replace((HERE/'internal_distance.inc').read_text()+'\n',''),(SOURCE/'runtime/src/psx_cycles.c').read_text())
        seam=(HERE/'interrupt_seam.inc').read_text()
        for item in ['!in_exception','!s_defer_switch_pending','!np_active','!g_dirty_interp_active','!g_dirty_safe_resume_pc','!(i_stat & i_mask)','COP0_CAUSE','COP0_SR']:
            self.assertIn(item,seam)
        start=irq.index('void psx_check_interrupts(CPUState* cpu) {')
        self.assertLess(irq.index('psx_cyc_batch_flush();',start),irq.index(seam,start))
        self.assertLess(irq.index(seam,start),irq.index('s_irq_path_entry++;',start))
        helper=(HERE/'internal_distance.inc').read_text()
        self.assertIn('devices_cycles_to_next_internal_event()',helper)
        self.assertNotIn('devices_cycles_to_next_idle_event',helper)
        host=out['runtime/src/srw_visual_skip_runtime_host.inc'].decode()
        self.assertIn('srw_visual_wait_boundary(value ? 1 : 0);',host)
        self.assertIn('static void srw_visual_skip_cancel_host(bool new_timeline) {\n    srw_visual_wait_boundary(0);',host)
        self.assertNotIn('runtime/src/psx_sdl_audio.cpp',out)
        self.assertEqual(out['runtime/include/host_output_scope.h'],p.v4.prepare(SOURCE)['runtime/include/host_output_scope.h'])
    def test_pins_and_no_existing_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'src';source.mkdir()
            for name in set(p.PINS)|set(p.v4.PINS):
                dst=source/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((SOURCE/name).read_bytes())
            changed=source/'runtime/src/interrupts.c';changed.write_bytes(changed.read_bytes()+b' ')
            target=root/'new'
            with self.assertRaises(ValueError):p.materialize(source,BOOT,GENERATED,target,root,True)
            self.assertFalse(target.exists())
            changed.write_bytes((SOURCE/'runtime/src/interrupts.c').read_bytes())
            manifest=p.materialize(source,BOOT,GENERATED,target,root,True)
            for name,digest in manifest['outputs'].items():self.assertEqual(p.sha((target/name).read_bytes()),digest)
            with self.assertRaises(ValueError):p.materialize(source,BOOT,GENERATED,target,root,True)
    def test_boundaries_are_local(self):
        text=(HERE/'wait_runtime.cpp').read_text()
        for forbidden in ['g_idle_skip_enabled =','g_idle_skip_ext=','spu_output','cdrom_','SDL_','cpu->pc =','cpu->pc=','psx_dispatch','psx_mod_set_']:
            self.assertNotIn(forbidden,text)
        self.assertEqual(text.count('cpu->write_word('),1)
        self.assertEqual(text.count('std::fprintf('),1)
        self.assertIn('[srw-visual-wait] applications=%llu\\n',text)
        self.assertIn('cpu->write_word(plan.timeout_address,plan.old_timeout-plan.iterations)',text)
        self.assertIn('srw_visual_wait_internal_distance()<=plan.cycles',text)
        helper=(HERE/'plain_word.inc').read_text()
        for guard in ['sr_ptr != &cpu->cop0[12]','g_overlay_flush_pending_cycles','overlay_watch_bitmap','g_dirty_ram_exec_page_bitmap']:
            self.assertIn(guard,helper)
if __name__=='__main__':unittest.main()
