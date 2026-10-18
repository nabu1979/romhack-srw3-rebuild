#!/usr/bin/env python3
from pathlib import Path
import importlib.util,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
spec=importlib.util.spec_from_file_location('wait_v3_prepare',HERE/'prepare_wait.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
SOURCE=ROOT/'private/psxrecomp-bullseye';BOOT=ROOT/'private/project/disc/SLPS_025.30';GEN=ROOT/'private/project/generated'
def fixtures():
    old=p.base.prepare(SOURCE,BOOT,GEN);new=p.prepare(SOURCE,BOOT,GEN)
    for label,out in [('old',old),('new',new)]:
        d=HERE/'.build'/label;d.mkdir(parents=True,exist_ok=True)
        for n,data in out.items():
            if Path(n).name in ['wait_runtime.cpp','wait_runtime.h','wait_plan.cpp','wait_plan.h','wait_decisions.h','srw_visual_wait_expected.h']:(d/Path(n).name).write_bytes(data)
        # Same pure fakehost fixture as frozen v2, reconstructed without editing v2.
        t=(p.base.base.base.wait.HERE/'test_wait_runtime.cpp').read_text()
        t=t.replace('static void passes(unsigned count,int safe=1){','static void passes(unsigned count,int safe=1,int origin=1,bool duplicates=false){')
        t=t.replace('srw_visual_wait_note(&cpu,0x800fd010,safe);','srw_visual_wait_note(&cpu,0x800fd010,safe,origin);if(duplicates)srw_visual_wait_note(&cpu,0x800fd010,safe,0);')
        t=t.replace('srw_visual_wait_note(&cpu,0x800fd058,safe);','srw_visual_wait_note(&cpu,0x800fd058,safe,origin);if(duplicates)srw_visual_wait_note(&cpu,0x800fd058,safe,0);')
        t=t.replace('srw_visual_wait_note(&cpu,0x800fd010,0);','srw_visual_wait_note(&cpu,0x800fd010,0,0);').replace('srw_visual_wait_note(&cpu,0x80000000,1);','srw_visual_wait_note(&cpu,0x80000000,1,0);')
        t=t.replace('int main(){',(p.base.HERE/'test_native_evidence.inc').read_text()+'\n'+(HERE/'test_idempotent.inc').read_text()+'\nint main(){')
        t=t.replace('    std::printf("PASS %llu checks','    native_evidence_test();idempotent_test();\n    std::printf("PASS %llu checks')
        # Pure-test introspection checks the invariant at EVERY adapter reset.
        t=t.replace('#include "wait_runtime.cpp"','#include "wait_plan.h"\nstatic void test_invariant();\nstatic unsigned srw_test_invariant_checks=0;\nuint64_t srw_test_planner_reset_calls=0;\n#include "wait_runtime.cpp"')
        t=t.replace('static CPUState cpu;','''static CPUState cpu;
static void test_invariant(){
    ++srw_test_invariant_checks;
    if(native_evidence_valid)return;
    const srw3::visual_wait::Planner empty;
    check(planner.test_empty()==empty.test_empty()&&planner.test_empty(),"invalid evidence implies all semantic planner fields default");
}''')
        (d/'test_wait_runtime.cpp').write_text(t)
        runtime=(d/'wait_runtime.cpp').read_text().replace('void reset_evidence() noexcept {','void reset_evidence() noexcept {test_invariant();')
        (d/'wait_runtime.cpp').write_text(runtime)
        plan=(d/'wait_plan.cpp').read_text().replace('namespace srw3::visual_wait {','extern uint64_t srw_test_planner_reset_calls;\nnamespace srw3::visual_wait {',1).replace('void Planner::reset() noexcept {','void Planner::reset() noexcept {++srw_test_planner_reset_calls;')
        (d/'wait_plan.cpp').write_text(plan)
        header=(d/'wait_plan.h').read_text().replace('    void reset() noexcept;','''    bool test_empty() const noexcept {
        const Observation z{};
        return previous_.scope==0&&previous_.conditions==0&&previous_.pc==0&&previous_.cycle==0&&
            previous_.stores==0&&previous_.mmio==0&&previous_.timeout_address==0&&previous_.timeout==0&&
            previous_.vsync==0&&previous_.distance==0&&previous_.cpu==z.cpu&&quantum_==0&&streak_==0&&!anchored_&&!saw_inner_;
    }
    void reset() noexcept;''')
        (d/'wait_plan.h').write_text(header)
class Tests(unittest.TestCase):
 def test_one_exact_change(self):
  old=p.base.prepare(SOURCE,BOOT,GEN);new=p.prepare(SOURCE,BOOT,GEN)
  self.assertEqual(set(old),set(new));self.assertEqual([n for n in old if old[n]!=new[n]],['runtime/src/wait_runtime.cpp'])
  restored=new['runtime/src/wait_runtime.cpp'].decode().replace((HERE/'reset_evidence.inc').read_text(),p.OLD)
  self.assertEqual(restored.encode(),old['runtime/src/wait_runtime.cpp'])
 def test_invariant_source_writers(self):
  s=p.base.prepare(SOURCE,BOOT,GEN)['runtime/src/wait_runtime.cpp'].decode()
  self.assertEqual(s.count('planner.observe('),1)
  self.assertEqual(s.count('native_evidence_valid=false'),2) # static init and reset
  self.assertEqual(s.count('native_evidence_valid=true'),1)
  self.assertIn('native_evidence_cpu=cpu;native_evidence_valid=true;\n    Decision decision',s)
  self.assertLess(s.index('native_evidence_valid=true'),s.index('planner.observe('))
if __name__=='__main__':fixtures();unittest.main()
