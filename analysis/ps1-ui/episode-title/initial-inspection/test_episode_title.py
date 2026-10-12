# SPDX-License-Identifier: MIT
import copy, struct, unittest
from inspect_episode_title import fields, snapshot_ram, relative_target, require, validate_resume_boundaries, sha

def varint(n):
    out=bytearray()
    while n>=128:out.append((n&127)|128);n>>=7
    out.append(n);return bytes(out)
def field(n,b):return varint((n<<3)|2)+varint(len(b))+b

class Contracts(unittest.TestCase):
    def test_fields_and_unknown_values(self):
        self.assertEqual(fields(field(1,b'v4')+b'\x10\x04'),[(1,2,b'v4'),(2,0,4)])
    def test_truncation_and_bad_wire(self):
        for b in [b'\x0a\x05xy',b'\x80',b'\x0f',b'\x00',b'\x0d\x00',b'\x09\x00']:
            with self.assertRaises(ValueError):fields(b)
    def test_snapshot_shape_and_negative_controls(self):
        ram=bytes(8388608);self.assertEqual(snapshot_ram(field(3,field(1,ram))),ram)
        for b in [b'',field(3,field(1,b'short')),field(3,field(2,ram)),field(3,field(1,ram)+field(1,ram))]:
            with self.assertRaises(ValueError):snapshot_ram(b)
    def test_signed_relative_transfer(self):
        b=bytearray(20);b[0]=6;struct.pack_into('<i',b,1,-9)
        self.assertEqual(relative_target(b,0x8000f800,4),0x8000f7f8)
        struct.pack_into('<h',b,1,7);self.assertEqual(relative_target(b,0x8000f800,2),0x8000f808)
    def test_require_remains_in_optimized_python(self):
        with self.assertRaises(ValueError):require(False,'negative')

class ResumeContracts(unittest.TestCase):
    def fixture(self):
        observer=b'bounded local observer test fixture'
        run={'observer_sha256':sha(observer)}
        events=[{'kind':'title_sound_enqueue','frame':140,'command':0x0d017001},
                {'kind':'title_audio_wait_pass','frame':223,'audio_flag':0,'audio_pending':0,'audio_state':2},
                {'kind':'selected_vm_fetch','frame':301,'fetch_pc':0x80010c8c,'fetch_opcode':0x80},
                {'kind':'complete','frame':900}]
        return events,run,observer
    def test_positive_complete_boundaries(self):
        result=validate_resume_boundaries(*self.fixture())
        self.assertTrue(result['executed_observer_matches_public_source'])
        self.assertEqual(result['terminal_complete_frame'],900)
    def test_idle_each_required_field_rejects_mutation_and_missing(self):
        for field,bad in [('frame',224),('audio_flag',1),('audio_pending',1),('audio_state',3)]:
            for missing in (False,True):
                with self.subTest(field=field,missing=missing):
                    events,run,observer=self.fixture()
                    if missing:events[1].pop(field)
                    else:events[1][field]=bad
                    with self.assertRaises(ValueError):validate_resume_boundaries(events,run,observer)
    def test_original_vm_return_rejects_missing_duplicate_or_changed(self):
        for mode in ['missing','duplicate','frame','fetch_pc','fetch_opcode']:
            with self.subTest(mode=mode):
                events,run,observer=self.fixture()
                if mode=='missing':events.pop(2)
                elif mode=='duplicate':events.insert(2,copy.deepcopy(events[2]))
                else:events[2][mode]+=1
                with self.assertRaises(ValueError):validate_resume_boundaries(events,run,observer)
    def test_completion_rejects_missing_changed_or_nonterminal(self):
        for mode in ['missing','frame','nonterminal','duplicate','order']:
            with self.subTest(mode=mode):
                events,run,observer=self.fixture()
                if mode=='missing':events.pop()
                elif mode=='frame':events[-1]['frame']=899
                elif mode=='nonterminal':events.append({'kind':'unexpected'})
                elif mode=='duplicate':events.append(copy.deepcopy(events[-1]))
                else:events[1],events[2]=events[2],events[1]
                with self.assertRaises(ValueError):validate_resume_boundaries(events,run,observer)
    def test_observer_rejects_hash_mutation_missing_and_changed_source(self):
        for mode in ['hash','missing','source']:
            with self.subTest(mode=mode):
                events,run,observer=self.fixture()
                if mode=='hash':run['observer_sha256']='0'*64
                elif mode=='missing':run.pop('observer_sha256')
                else:observer+=b'changed'
                with self.assertRaises(ValueError):validate_resume_boundaries(events,run,observer)

if __name__=='__main__':unittest.main()
