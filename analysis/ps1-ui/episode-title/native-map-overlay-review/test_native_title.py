# SPDX-License-Identifier: MIT
"""Three pure delta checks plus fourteen private-recorded evidence checks."""
import copy
import unittest
import audit_native_title as a

class PureDeltaTests(unittest.TestCase):
    def fixture(self):
        old=bytearray(1230848);new=bytearray(old)
        for i,v in a.PATCH.items():old[i]=v^255;new[i]=v
        job=bytearray(53889);job[0x1ac5]=102;modified=bytearray(job);modified[0x1ac5]=180
        return old,new,job,modified
    def test_exact_delta(self):a.delta_gate(*self.fixture())
    def test_extra_EXE_byte(self):
        old,new,j,n=self.fixture();new[5000]=1
        with self.assertRaisesRegex(ValueError,'eight-byte delta'):a.delta_gate(old,new,j,n)
    def test_extra_job_byte(self):
        old,new,j,n=self.fixture();n[100]=1
        with self.assertRaisesRegex(ValueError,'one-byte delta'):a.delta_gate(old,new,j,n)

class RecordedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.static_report,cls.static=a.static_audit();cls.original=a.load_runtime()
    def setUp(self):self.c=copy.deepcopy(self.original)
    def event(self,k,**kw):return a.one(self.c['events'],k,**kw)
    def remove(self,p):
        self.c['events']=[x for x in self.c['events']if not p(x)]
        for i,x in enumerate(self.c['events'],1):x['seq']=i
    def reject(self,m):
        with self.assertRaisesRegex(ValueError,m):a.runtime_gate(self.c,self.static)
    def test_valid_recorded_run(self):self.assertEqual(a.runtime_gate(self.c,self.static)['injected_bytes'],0)
    def test_missing_natural_job(self):self.c['loaded_job']=b'';self.reject('natural whole job')
    def test_injection_claim(self):self.c['run']['ram_injection']=True;self.reject('native run contract ram_injection')
    def test_missing_counter_step(self):
        self.remove(lambda x:x['kind']=='title_hold_decrement'and x['ordinal']==1);self.reject('counter object/count')
    def test_wrong_180_timing(self):self.event('title_hold_complete')['elapsed_vsyncs']=179;self.reject('180 delay elapsed')
    def test_voice_present(self):
        next(x for x in self.c['events']if x['kind']=='sound_enqueue')['command']=0x0d017001;self.reject('title voice absent')
    def test_placement_missing(self):
        self.remove(lambda x:x['kind']=='placement_committed'and x['placement_kind']=='generated_placement'and x['ordinal']==1);self.reject('native placement count')
    def test_event_return_missing(self):
        self.remove(lambda x:x['kind']=='selected_vm_fetch'and x['fetch_pc']==0x80010ccd);self.reject('unique selected_vm_fetch')
    def test_wrong_stop(self):self.event('complete')['frame']+=1;self.reject('native stop boundary')
    def test_map_off(self):
        self.c['metadata']['video-0000']['state']['map_flags']&=~1;self.reject('map title overlay visibility')
    def test_source_changed(self):self.c['sources']['observer']+='\n';self.reject('executed source identity')
    def test_opening_regression(self):
        next(x for x in self.c['opening']if x['kind']=='native_return')['preserved']['s0']^=1;self.reject('opening non-timing event difference')
    def test_sector_ECC_corrupt(self):
        lba,x,y,start,src,dst=self.static['sector_samples'][0];bad=bytearray(y);bad[2200]^=1
        errors,_=self.static['disc'].check_sector(lba,x,bytes(bad),{lba},start,src,dst)
        self.assertTrue(any('ecc_'in z for z in errors))
    def test_undeclared_sector(self):
        lba,x,y,start,src,dst=self.static['sector_samples'][0]
        errors,_=self.static['disc'].check_sector(lba+1,x,y,{lba},start,src,dst)
        self.assertIn('undeclared_sector_change',errors)

if __name__=='__main__':unittest.main(verbosity=2)
