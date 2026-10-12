# SPDX-License-Identifier: MIT
"""Fail-closed negative controls against the independent raw-evidence audit."""
import copy
from pathlib import Path
import unittest
import audit_map_title as audit

ROOT=Path(__file__).resolve().parents[3]

class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.original=audit.load(ROOT)
    def setUp(self):self.c=copy.deepcopy(self.original)
    def arm(self,name='candidate'):return self.c['arms'][name]
    def event(self,kind,name='candidate',**match):return audit.only(self.arm(name)['events'],kind,**match)
    def remove(self,predicate,name='candidate'):
        a=self.arm(name);a['events']=[x for x in a['events'] if not predicate(x)]
        for i,x in enumerate(a['events'],1):x['seq']=i
    def reject(self,message):
        with self.assertRaisesRegex(ValueError,message):audit.evaluate(self.c)
    def test_valid_pair(self):self.assertIn('PASS',audit.evaluate(self.c)['verdict'])
    def test_missing_baseline_voice(self):
        self.remove(lambda x:x['kind']=='sound_enqueue' and x['command']==audit.VOICE,'baseline');self.reject('dedicated voice count')
    def test_candidate_voice_present(self):
        next(x for x in self.arm()['events'] if x['kind']=='sound_enqueue')['command']=audit.VOICE;self.reject('dedicated voice count')
    def test_map_bit_false(self):
        self.arm()['captures']['before-title']['state']['map_flags']&=~1;self.reject('map/overlay title visibility')
    def test_stale_overlay(self):
        self.event('selected_vm_fetch',fetch_pc=0x80010c77)['state']['overlay_enable1']=1;self.reject('stale overlay precondition')
    def test_missing_placement(self):
        self.remove(lambda x:x['kind']=='generated_placement' and x['ordinal']==1);self.reject('placement count')
    def test_missing_commit(self):
        self.remove(lambda x:x['kind']=='existing_placement' and x['ordinal']==1 and 'actual'in x);self.reject('placement count')
    def test_bad_commit(self):
        next(x for x in self.arm()['events'] if 'actual'in x)['actual']^=1;self.reject('placement commit identity')
    def test_wrong_callee_observation(self):
        next(x for x in self.arm()['events'] if 'actual'in x)['cpu_pc']+=4;self.reject('placement delay-slot observation')
    def test_missing_event_return(self):
        self.remove(lambda x:x['kind']=='selected_vm_fetch' and x['fetch_pc']==0x80010ccd);self.reject('unique event selected_vm_fetch')
    def test_wrong_stop(self):
        self.event('complete')['frame']+=1;self.reject('stop boundary')
    def test_out_of_scope_patch(self):
        next(x for x in self.arm()['events'] if x['kind']=='patch_applied')['address']+=16;self.reject('patch scope')
    def test_unlogged_ram_edit(self):
        r=bytearray(self.arm()['ram']['background-entry']);r[0x11000]^=1;self.arm()['ram']['background-entry']=bytes(r);self.reject('exact eight-byte runtime patch boundary')
    def test_pc_write_claim(self):
        self.arm()['run']['pc_or_register_writes']=1;self.reject('arm terminal/scope')
    def test_protected_file_changed(self):
        self.arm()['run']['after_sha256']['disc']='0'*64;self.reject('arm source/protected identity')
    def test_wrong_snapshot(self):
        self.c['snapshot_ram']=b'bad';self.reject('snapshot/initial RAM identity')
    def test_source_changed(self):
        self.c['observer']+='\nregs.pc = 0\n';self.reject('observer/runner contents')
    def test_palette_corrupt(self):
        p=bytearray(self.arm()['palettes']['title-0240']);p[-1]^=1;self.arm()['palettes']['title-0240']=bytes(p);self.reject('map CLUT0..15 preservation')
    def test_other_audio_changed(self):
        next(x for x in self.arm()['events'] if x['kind']=='sound_enqueue')['command']^=1;self.reject('other audio sequence/callsite order')
    def test_audio_wait_missing(self):
        self.remove(lambda x:x['kind']=='title_audio_wait_pass');self.reject('unique event title_audio_wait_pass')
    def test_title_job_missing(self):
        self.remove(lambda x:x['kind']=='title_job_node' and x['job_pc']==0x801c1ab9);self.reject('title glyph job coverage')
    def test_title_job_changed(self):
        self.event('title_job_node',job_pc=0x801c1ab9)['opcode']^=1;self.reject('title glyph/job identities/order')
    def test_cleanup_signal_missing(self):
        self.remove(lambda x:x['kind']=='signal_set' and x['signal_argument']==0x15);self.reject('unique event signal_set')
    def test_bad_setup(self):
        self.event('first_map_loop_setup')['state']['vm_argument']+=1;self.reject('first 84/00 setup handler')
    def test_stale_post_title_overlay(self):
        r=bytearray(self.arm()['ram']['event-call']);r[0x157b23+35*0x12c]|=1;self.arm()['ram']['event-call']=bytes(r);self.reject('all36 overlay slots disabled')
    def test_wrong_voice_return(self):
        self.event('title_voice_return')['return_value']=0;self.reject('voice handler return protocol')
    def test_changed_scenario_pool(self):
        r=bytearray(self.arm()['ram']['final']);r[0x191420]^=1;self.arm()['ram']['final']=bytes(r);self.reject('scenario/state/unit pool equality')

if __name__=='__main__':unittest.main(verbosity=2)
