# SPDX-License-Identifier: MIT
import unittest
from aggregate import gate,project
class GateTests(unittest.TestCase):
    def r(self,presence=1,flags=0x740,pos=0x1504):
        return dict(unit_byte_index=0,word1586=presence,word1306=flags,word1506=pos)
    def test_zero_presence(self):self.assertEqual(gate(self.r(0),0x1504,0x60,2),'presence_zero')
    def test_relation(self):self.assertEqual(gate(self.r(flags=0x6c0),0x1504,0x60,2),'relation_mask')
    def test_far(self):self.assertEqual(gate(self.r(pos=0x0201),0x1504,0x60,2),'distance')
    def test_near_category(self):self.assertEqual(gate(self.r(flags=0x440,pos=0x1505),0x1504,0x60,2),'accepted')
    def test_selector_three(self):self.assertEqual(gate(self.r(flags=0x440),0x1504,0x60,3),'target_mask')
    def test_unknown_stays_unknown(self):self.assertEqual(gate(self.r(flags=0xa40),0x1504,0x60,2),'unknown_category')
    def test_missing_trace_rejected(self):
        with self.assertRaises(ValueError):project([])

# Completely self-authored synthetic metadata, not a game RAM/ROM fixture.
import copy

def fixture():
    rows=[]
    for i in range(64):
        flags=0x6c0 if i<9 else 0x740
        rows.append(dict(unit_byte_index=i*2,word1586=(45 if i==6 else 1) if i<9 or 24<=i<40 else 0,word1306=flags,word1506=0x1504 if i<9 else 0x0101))
    def event(kind,weapon=34,index=8,before=True):
        return dict(kind=kind,before=before,weapon_id=weapon,source_index=12,active_cache_byte_index=index,source_word1506=0x1504,source_word1487=0x60,dp_word2e=6,selector_0e9b=2,en1786_unit12=200,pc=0x98c7,cpu=dict(dp=0,dbr=1,e=0,p=3),cache=dict(mount=0x2022,record01=0,record45=0x2801,record67=140,record89=5,record1011=0x1c4))
    out=[event('callee_entry',w,i*2) for i,w in enumerate([30,31,32,33])]
    en=event('callee_entry');en['candidate_rows']=rows;out.append(en)
    for row in rows:
        e=event('candidate_probe');e['candidate']=row;out.append(e)
    e=event('callee_return');e['pc']=0x992f;out.append(e)
    e=event('caller_return');e['pc']=0x9884;out.append(e)
    out.append(event('reject_write'))
    e=event('reject_write',before=False);e['cache']['mount']=0xa022;out.append(e)
    out.append(event('callee_entry',35,10))
    out.append(dict(kind='observer_end',en_changes=0,consumption_boundary_hits=0))
    return out

class TraceTests(unittest.TestCase):
    def rejected(self,mutate):
        data=fixture();mutate(data)
        with self.assertRaises(ValueError):project(data)
    def test_positive_metadata(self):self.assertEqual(project(fixture())['candidate_projection']['accepted_count'],0)
    def test_mutated_binding(self):self.rejected(lambda d:d[-5].update(source_index=14))
    def test_reordered_lifecycle(self):
        def mutate(d):d[-6],d[-5]=d[-5],d[-6]
        self.rejected(mutate)
    def test_dropped_probe(self):self.rejected(lambda d:d.pop(5))
    def test_duplicate_return(self):self.rejected(lambda d:d.insert(-5,copy.deepcopy(d[-6])))
    def test_mutated_dp_count(self):self.rejected(lambda d:d[0].update(dp_word2e=5))
    def test_mutated_weapon_order(self):self.rejected(lambda d:d[0].update(weapon_id=31))
    def test_probe_outside_interval(self):
        def mutate(d):d.insert(0,d.pop(5))
        self.rejected(mutate)

if __name__=='__main__':unittest.main()
