#!/usr/bin/env python3
from pathlib import Path
import importlib.util,re,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
s=importlib.util.spec_from_file_location('p',HERE/'prepare_wait.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
SOURCE=ROOT/'private/psxrecomp-bullseye';BOOT=ROOT/'private/project/disc/SLPS_025.30';GEN=ROOT/'private/project/generated'
def fixtures():
    out=p.prepare(SOURCE,BOOT,GEN);build=HERE/'.build';build.mkdir(exist_ok=True)
    for n,data in out.items():
        if Path(n).name in ['wait_runtime.cpp','wait_runtime.h','wait_plan.cpp','wait_plan.h','wait_decisions.h','srw_visual_wait_expected.h']:(build/Path(n).name).write_bytes(data)
    text=(p.base.base.wait.HERE/'test_wait_runtime.cpp').read_text()
    text=text.replace('static void passes(unsigned count,int safe=1){','static void passes(unsigned count,int safe=1,int origin=1,bool duplicates=false){')
    text=text.replace('srw_visual_wait_note(&cpu,0x800fd010,safe);','srw_visual_wait_note(&cpu,0x800fd010,safe,origin);if(duplicates)srw_visual_wait_note(&cpu,0x800fd010,safe,0);')
    text=text.replace('srw_visual_wait_note(&cpu,0x800fd058,safe);','srw_visual_wait_note(&cpu,0x800fd058,safe,origin);if(duplicates)srw_visual_wait_note(&cpu,0x800fd058,safe,0);')
    text=text.replace('srw_visual_wait_note(&cpu,0x800fd010,0);','srw_visual_wait_note(&cpu,0x800fd010,0,0);')
    text=text.replace('srw_visual_wait_note(&cpu,0x80000000,1);','srw_visual_wait_note(&cpu,0x80000000,1,0);')
    text=text.replace('int main(){',(HERE/'test_native_evidence.inc').read_text()+'\nint main(){')
    text=text.replace('    std::printf("PASS %llu checks','    native_evidence_test();\n    std::printf("PASS %llu checks')
    (build/'test_wait_runtime.cpp').write_text(text)
class Tests(unittest.TestCase):
    def test_changed_outputs(self):
        old=p.base.prepare(SOURCE,BOOT,GEN);new=p.prepare(SOURCE,BOOT,GEN)
        self.assertEqual(set(new)-set(old),{'generated/SLPS_025.30_full_172.c'})
        self.assertEqual({n for n in old if old[n]!=new[n]},{'runtime/src/interrupts.c','runtime/src/wait_runtime.cpp','runtime/include/wait_runtime.h'})
        self.assertEqual(new['runtime/src/wait_plan.cpp'],old['runtime/src/wait_plan.cpp'])
    def test_original_irq_body_restorable(self):
        old=p.base.prepare(SOURCE,BOOT,GEN)['runtime/src/interrupts.c'].decode();new=p.patch_interrupts(old)
        new=new.replace((HERE/'native_irq.inc').read_text(),'').replace((HERE/'native_seam.inc').read_text(),(p.base.base.wait.HERE/'interrupt_seam.inc').read_text())
        new=new.replace('static void srw_check_interrupts_impl(CPUState* cpu, int native_wait_origin) {','void psx_check_interrupts(CPUState* cpu) {')
        self.assertEqual(new,old)
        self.assertNotRegex((HERE/'native_irq.inc').read_text(),r'static\s+[^;]*origin')
    def test_shard_exact_restore(self):
        old=(GEN/'SLPS_025.30_full_172.c').read_text();new=p.patch_shard(old)
        self.assertEqual(new.count('srw_visual_wait_check_native(cpu,'),2)
        new=new.replace('#include "wait_runtime.h" /* SRW scoped native wait origin */\n','')
        for pc in ['800FD010','800FD058']:
            new=new.replace(f'srw_visual_wait_check_native(cpu, 0x{pc}u); /* SRW native wait origin */',f'psx_check_interrupts_at(cpu, 0x{pc}u);')
        self.assertEqual(new,old)
    def test_memory_cycle_mutation_unchanged(self):
        old=p.base.prepare(SOURCE,BOOT,GEN)['runtime/src/wait_runtime.cpp'].decode();new=p.patch_runtime(old)
        self.assertEqual(old[old.index('    busy=true;'):],new[new.index('    busy=true;'):])
        for pattern in [r'word\(ram,[^\n;]*?\)',r'snapshot\(\*cpu\)',r'srw_visual_wait_plain_word\([^\n;]*?\)',r'srw_visual_wait_internal_distance\(\)']:
            self.assertEqual(re.findall(pattern,old),re.findall(pattern,new))
        self.assertIn('return; // Generic boundaries can never learn, plan, or apply.',new)
    def test_output_identity(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);bad=root/'bad';bad.write_bytes(b'bad')
            with self.assertRaises(ValueError):p.materialize(SOURCE,bad,GEN,root/'out',root,True)
            self.assertFalse((root/'out').exists())
            meta=p.materialize(SOURCE,BOOT,GEN,root/'out',root,True)
            for n,h in meta['outputs'].items():self.assertEqual(p.sha((root/'out'/n).read_bytes()),h)
            with self.assertRaises(ValueError):p.materialize(SOURCE,BOOT,GEN,root/'out',root,True)
if __name__=='__main__':fixtures();unittest.main()
