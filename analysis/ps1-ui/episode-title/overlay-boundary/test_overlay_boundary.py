# SPDX-License-Identifier: MIT
import copy
import struct
import unittest
import inspect_overlay_boundary as m


def fixture():
    points=[(0x801c1826,140),(0x801c1828,140),(0x801c182a,223),(0x801c182c,223),(0x801c182e,274),(0x801c1831,290),(0x80010c8c,301)]
    events=[{'kind':'selected_vm_fetch','fetch_pc':pc,'frame':frame} for pc,frame in points]
    for label,count,first,last in [('placement_builder',16,605,607),('existing_placement',9,887,888)]:
        events.append({'kind':'exec_summary','frame':900,'label':label,'count':count,'first_frame':first,'last_frame':last})
    events.append({'kind':'complete','frame':900})
    for i,e in enumerate(events,1):e['seq']=i
    return events


class BoundaryTests(unittest.TestCase):
    def test_known_trace(self):
        self.assertEqual(len(m.check_events(fixture())),7)

    def test_milestone_corruption(self):
        for i in range(7):
            for field in ['fetch_pc','frame']:
                e=fixture();e[i][field]+=1
                with self.subTest(i=i,field=field),self.assertRaises(ValueError):m.check_events(e)

    def test_missing_and_duplicate(self):
        for i in range(7):
            e=fixture();e.pop(i)
            for n,x in enumerate(e,1):x['seq']=n
            with self.subTest(i=i),self.assertRaises(ValueError):m.check_events(e)
        e=fixture();e.insert(1,copy.deepcopy(e[0]))
        for n,x in enumerate(e,1):x['seq']=n
        with self.assertRaises(ValueError):m.check_events(e)

    def test_terminal_and_placement(self):
        e=fixture();e.pop()
        with self.assertRaises(ValueError):m.check_events(e)
        for i in (7,8):
            e=fixture();e[i]['count']-=1
            with self.assertRaises(ValueError):m.check_events(e)

    def test_same_frame_order(self):
        e=fixture();e[0],e[1]=e[1],e[0]
        for n,x in enumerate(e,1):x['seq']=n
        with self.assertRaises(ValueError):m.check_events(e)

    def test_relative_signed_and_candidate(self):
        self.assertEqual(m.relative_target(struct.pack('<h',2),0x80010c78,0,2),0x80010c7a)
        self.assertEqual(m.relative_target(struct.pack('<h',-2),0x801c0002,0,2),0x801c0000)
        with self.assertRaises(ValueError):m.relative_target(b'\x00',0,0,2)
        with self.assertRaises(ValueError):m.relative_target(b'\0'*4,0,0,3)

    def test_suffix_rejects_unknown(self):
        r=bytearray(0x1c1add);r[0x1c19f8]=0xfe
        with self.assertRaises(ValueError):m.walk_live_job_suffix(r)

    def test_nodes_fail_closed(self):
        r=bytearray(4);r[:2]=bytes((0x69,0x14));m.check_nodes(r,[(0x80000000,0x69,0x14)])
        r[1]=0
        with self.assertRaises(ValueError):m.check_nodes(r,[(0x80000000,0x69,0x14)])

    def test_protobuf_and_bounds(self):
        for b in (b'',b'\x1a\x7f',b'\x1a\x00\x1a\x00',b'\x00',b'\x80'*11):
            with self.subTest(b=b),self.assertRaises(ValueError):m.snapshot_ram(b)
        with self.assertRaises(ValueError):m.word(b'\0'*4,-1)
        with self.assertRaises(ValueError):m.word(b'\0'*4,1)

if __name__=='__main__':unittest.main()
