#!/usr/bin/env python3
from pathlib import Path
import importlib.util,re,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
s=importlib.util.spec_from_file_location('p',HERE/'prepare_wait_admission.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
SOURCE=ROOT/'private/psxrecomp-bullseye';BOOT=ROOT/'private/project/disc/SLPS_025.30';GEN=ROOT/'private/project/generated'
def fixtures():
    out=p.prepare(SOURCE,BOOT,GEN);build=HERE/'.build';build.mkdir(exist_ok=True)
    for n,data in out.items():
        if Path(n).name in ['wait_runtime.cpp','wait_plan.cpp','wait_plan.h','wait_runtime.h','wait_decisions.h','srw_visual_wait_expected.h']:(build/Path(n).name).write_bytes(data)
    runtime_test=(p.base.wait.HERE/'test_wait_runtime.cpp').read_text()
    runtime_test=runtime_test.replace('    std::printf("PASS %llu checks', '    ready();g_dirty_interp_active=1;passes(8,0);check(writes==0,"dirty wrapper remains refused at unsafe boundary");srw_visual_wait_boundary(0);\n    std::printf("PASS %llu checks')
    (build/'test_wait_runtime.cpp').write_text(runtime_test)
    old=(p.base.wait.HERE/'wait_plan.h').read_text().replace('SRW_VISUAL_WAIT_PLAN_H','SRW_VISUAL_WAIT_OLD_PLAN_H').replace('srw3::visual_wait','srw3::visual_wait_old')
    (build/'old_plan.h').write_text(old)
    old=(p.base.wait.HERE/'wait_plan.cpp').read_text().replace('"wait_plan.h"','"old_plan.h"').replace('srw3::visual_wait','srw3::visual_wait_old')
    (build/'old_plan.cpp').write_text(old)
class Tests(unittest.TestCase):
    def test_outputs(self):
        old=p.base.prepare(SOURCE,BOOT,GEN);new=p.prepare(SOURCE,BOOT,GEN)
        self.assertEqual(set(new)-set(old),{'runtime/include/wait_decisions.h'})
        self.assertEqual({n for n in old if old[n]!=new[n]}, {'runtime/include/wait_plan.h','runtime/src/wait_plan.cpp','runtime/src/wait_runtime.cpp'})
    def test_usable_exact_conditions(self):
        old=(p.base.wait.HERE/'wait_runtime.cpp').read_text();a=old.index('    return safe&&cpu&&');b=old.index(';',a)
        expression=old[a:b].replace('    return ','')
        terms=re.findall(r'^    SRW_WAIT_REQUIRE\((.*), [a-z_]+\)$',(HERE/'usable.inc').read_text(),re.M)
        norm=lambda x:re.sub(r'\s+','',x)
        self.assertEqual(norm(expression),norm('&&'.join(terms)))
    def test_mutation_and_read_sites_unchanged(self):
        old=(p.base.wait.HERE/'wait_runtime.cpp').read_text();new=p.patch_runtime(old)
        for pattern in [r'word\(ram,[^\n;]*?\)',r'snapshot\(\*cpu\)',r'srw_visual_wait_plain_word\([^\n;]*?\)',r'srw_visual_wait_internal_distance\(\)',r'cpu->write_word\([^\n;]*?\)',r'psx_advance_cycles\([^\n;]*?\)']:
            self.assertEqual(re.findall(pattern,old),re.findall(pattern,new))
        a=old.index('    busy=true;');self.assertEqual(old[a:],new[new.index('    busy=true;'):])
    def test_output_identity(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);bad=root/'bad';bad.write_bytes(b'bad')
            with self.assertRaises(ValueError):p.materialize(SOURCE,bad,GEN,root/'out',root,True)
            self.assertFalse((root/'out').exists())
            meta=p.materialize(SOURCE,BOOT,GEN,root/'out',root,True)
            for n,h in meta['outputs'].items():self.assertEqual(p.sha((root/'out'/n).read_bytes()),h)
            with self.assertRaises(ValueError):p.materialize(SOURCE,BOOT,GEN,root/'out',root,True)
if __name__=='__main__':fixtures();unittest.main()
