#!/usr/bin/env python3
import importlib.util, tempfile, unittest, re
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('p',HERE/'prepare_game_admission.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
BASE=HERE.parent.parent;GENERATED=BASE/'private/project/generated';BOOT=BASE/'private/project/disc/SLPS_025.30'
def fixtures():
    out,_=p.prepare(GENERATED,BOOT);build=HERE/'.build';build.mkdir(exist_ok=True)
    for name,data in out.items():
        if not name.endswith('.c'):(build/name).write_bytes(data)
    test=(HERE.parent/'visual-skip-game-recipe-v6/test_title_decoder.cpp').read_text()
    test=test.replace('struct FakeHost:Host {','struct FakeHost:Host {\n    unsigned reports=0;AdmissionCounters reported;\n    void admission_report(const AdmissionCounters& value) noexcept override {++reports;reported=value;}')
    marker='#ifdef SRW_TEST_RUNTIME_BRIDGE\nint main(){'
    assert test.count(marker)==1
    test=test.replace(marker,(HERE/'test_diagnostics.inc').read_text()+'\n'+marker)
    marker='int main(){\n    {Fixture f;f.request();'
    assert test.count(marker)==1
    test=test.replace(marker,'int main(){\n    diagnostic_test();\n    {Fixture f;f.request();')
    marker='f.note(SRW_VISUAL_ANIMATION_BEGIN);check(!f.h.on&&f.h.begins==0,"bad admission proof never calls host begin");'
    assert test.count(marker)==1
    test=test.replace(marker,marker+"""
        const AdmissionDecision reasons[]={AdmissionDecision::animation_ra_reject,AdmissionDecision::animation_sp_reject,
            AdmissionDecision::animation_saved_ra_reject,AdmissionDecision::animation_prefix_reject,
            AdmissionDecision::animation_return_reject,AdmissionDecision::animation_prefix_reject,
            AdmissionDecision::animation_primary_flag_reject,AdmissionDecision::animation_secondary_flag_reject,
            AdmissionDecision::animation_mapping_reject,AdmissionDecision::vm_owner_reject};
        check(f.h.reported.get(reasons[m])==1,"exact route condition classified without broadening");
""")
    (build/'test_title_decoder.cpp').write_text(test)
class Tests(unittest.TestCase):
    def test_changed_sources_only(self):
        old,_=p.v6.prepare(GENERATED,BOOT);new,meta=p.prepare(GENERATED,BOOT)
        self.assertEqual(set(new)-set(old),{'admission_counts.h'})
        self.assertEqual({n for n in old if old[n]!=new[n]}, {'title_decoder.h','srw_visual_title_decoder.cpp','srw_visual_runtime_bridge.cpp'})
        for name in p.v6.PINS:
            n=f'SLPS_025.30_full_{name}.c';self.assertEqual(new[n],old[n])
            self.assertEqual(p.v6.strip_insertions(new[n].decode()),(GENERATED/n).read_text())
        self.assertEqual(len(meta['sites']),16)
    def test_no_new_guest_reads_or_guard_relaxation(self):
        old=(HERE.parent/'visual-skip-game-recipe-v6/title_decoder.cpp').read_text();new=p.patch_decoder(old)
        # Existing RAM reads and CPU expressions stay in exactly the same order.
        for pattern in [r'r\.u\([^\n;]*?\)',r'r\.range\([^\n;]*?\)',r'g\[[^\]]+\]',r'c\.g\[[^\]]+\]']:
            self.assertEqual(re.findall(pattern,old),re.findall(pattern,new))
        self.assertEqual(new.count('policy_.sample(s)'),1)
        self.assertEqual(new.count('h.begin(lease)'),1)
        self.assertIn('if(!route||!r.ok){',new)
        self.assertIn('if(policy_.can_begin(lease,cap,true,true)!=Result::ok){',new)
        self.assertIn('if(!h.begin(lease)){',new)
        self.assertNotIn('std::fprintf',new)
    def test_route_shortcircuit_sequence(self):
        original=(HERE.parent/'visual-skip-game-recipe-v6/title_decoder.cpp').read_text()
        start=original.index('        const bool route=call_.valid&&call_.operand==animation')
        end=original.index('        const auto cap=',start)
        old=original[start:end].split('=',1)[1].strip().removesuffix(';')
        terms=re.findall(r'^            SRW_ANIMATION_REQUIRE\((.*), [a-z_]+\)$',(HERE/'route_predicate.inc').read_text(),re.M)
        normalize=lambda s:re.sub(r'\s+','',s)
        self.assertEqual(normalize(old),normalize('&&'.join(terms)))
    def test_materialization_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);bad=root/'bad';bad.write_bytes(b'bad')
            with self.assertRaises(ValueError):p.materialize(GENERATED,bad,root/'out',root)
            self.assertFalse((root/'out').exists())
            meta=p.materialize(GENERATED,BOOT,root/'out',root)
            for n,digest in meta['outputs'].items():self.assertEqual(p.sha((root/'out'/n).read_bytes()),digest)
            with self.assertRaises(ValueError):p.materialize(GENERATED,BOOT,root/'out',root)
if __name__=='__main__':fixtures();unittest.main()
