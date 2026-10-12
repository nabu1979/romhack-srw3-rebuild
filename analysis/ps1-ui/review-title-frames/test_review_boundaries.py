# SPDX-License-Identifier: MIT
"""Synthetic negative controls; no original game assets are embedded."""
import copy
import struct
import unittest
from review_boundaries import (Exe, check, decode_lz, digest, messages, read_varint,
                               render, snapshot_memory, verify_events)

def varint(value):
    result=bytearray()
    while value>127:
        result.append((value&127)|128)
        value >>= 7
    result.append(value)
    return bytes(result)

def field(number,value):
    return varint(number*8+2)+varint(len(value))+value

def event_fixture():
    def event(kind,frame,**kwargs):
        return dict(kind=kind,frame=frame,cycles=frame*100,selector=1,**kwargs)
    events=[event('snapshot_restored',0,vm_argument_pc=0x801c1825,vm_opcode=0x69),
            event('title_sound_enqueue',140,cpu_pc=0x80055410,command=0x0d017001),
            event('title_audio_wait_pass',223,cpu_pc=0x800dcfac,vm_argument_pc=0x801c1829,
                  audio_flag=0,audio_pending=0,audio_state=2)]
    for pc,op,frame in [(0x801c1826,0x81,140),(0x801c1828,0x62,140),(0x801c182a,0x6a,223),
                        (0x801c182c,0x69,223),(0x801c182e,0x70,274),(0x801c1831,8,290),(0x80010c8c,0x80,301)]:
        events.append(event('selected_vm_fetch',frame,fetch_pc=pc,fetch_opcode=op))
    for label,start,end,count in [('placement_builder',605,607,16),('existing_placement',887,888,9)]:
        events.append(event('exec_summary',900,label=label,first_frame=start,last_frame=end,count=count))
    events.sort(key=lambda e:e['frame'])
    events.append(event('complete',900))
    for index,item in enumerate(events,1):
        item['seq']=index
    return events

class IndependentReviewTests(unittest.TestCase):
    def test_explicit_gate_in_optimized_mode(self):
        with self.assertRaises(ValueError):
            check(False,'negative')
    def test_varint_and_message_errors(self):
        self.assertEqual(read_varint(b'\xac\x02',0),(300,2))
        for value in [b'\x80',b'\x80'*10+b'\x01',b'\xff'*9+b'\x02']:
            with self.assertRaises(ValueError):
                read_varint(value,0)
        for value in [b'\x00',b'\x0a\x02x',b'\x0d\x00',b'\x0f']:
            with self.assertRaises(ValueError):
                messages(value)
    def test_snapshot_identity_and_duplicates(self):
        ram=bytes(8*1024*1024)
        self.assertEqual(snapshot_memory(field(3,field(1,ram))),ram)
        for value in [b'',field(3,field(1,b'x')),field(3,field(1,ram)*2),field(3,field(1,ram))*2]:
            with self.assertRaises(ValueError):
                snapshot_memory(value)
    def test_signed_vm_transfers_and_address_bounds(self):
        data=bytearray(0x840)
        data[:8]=b'PS-X EXE'
        struct.pack_into('<II',data,0x18,0x80010000,0x40)
        data[0x800]=6
        struct.pack_into('<i',data,0x801,-17)
        struct.pack_into('<h',data,0x811,-7)
        exe=Exe(bytes(data),digest(data))
        self.assertEqual(exe.relative(0x80010000,4),0x8000fff0)
        self.assertEqual(exe.relative(0x80010010,2),0x8001000a)
        with self.assertRaises(ValueError):exe.relative(0x80010000,3)
        with self.assertRaises(ValueError):exe.read(0x7fffffff,4)
        with self.assertRaises(ValueError):exe.read(0x80010000,-1)
    def test_lz_literals_overlap_and_termination(self):
        self.assertEqual(decode_lz(b'\xff12345678\x40\0\0\0'),(b'12345678',13))
        self.assertEqual(decode_lz(b'\x82A\xff\0\0\0'),(b'AAA',6))
        self.assertEqual(decode_lz(b'\xa8A\xff\xfa\0\0\0'),(b'AAAAA',7))
    def test_lz_malformed_and_limits(self):
        for data in (b'',b'\xff',b'\0\xff',b'\x40\0\0'):
            with self.assertRaises(ValueError):decode_lz(data)
        with self.assertRaises(ValueError):decode_lz(b'\xff12345678\x40\0\0\0',4)
        with self.assertRaises(ValueError):decode_lz(b'',-1)
    def test_render_bank_nibble_transparency(self):
        palette=[0]*32
        palette[17]=0x801f
        palette[18]=0x83e0
        packed=bytes(32)+b'\x12'*32
        pixels=render([0x1001]*320,palette,packed)
        self.assertEqual(pixels[:2],[31,992])
        self.assertEqual(len(pixels),20480)
        self.assertEqual(set(render([1]*320,palette,bytes(64))),{None})
        self.assertEqual(set(render([0]*320,palette,b'\x11'*32)),{None})
        with self.assertRaises(ValueError):render([2]*320,palette,bytes(32))
    def test_event_positive(self):
        self.assertEqual(verify_events(event_fixture())['original_vm_resume_frame'],301)
    def test_shared_idle_negative_controls(self):
        for key,value in [('audio_flag',1),('audio_pending',1),('audio_state',3)]:
            events=event_fixture()
            next(e for e in events if e['kind']=='title_audio_wait_pass')[key]=value
            with self.assertRaises(ValueError):verify_events(events)
    def test_missing_resume_and_completion_rejected(self):
        for kind in ('complete','selected_vm_fetch'):
            events=[e for e in event_fixture()if not(e['kind']==kind and (kind=='complete' or e.get('fetch_pc')==0x80010c8c))]
            for n,e in enumerate(events,1):e['seq']=n
            with self.assertRaises(ValueError):verify_events(events)
    def test_event_selector_order_timing_and_placement(self):
        original=event_fixture()
        modifications=[(0,'selector',2),(1,'seq',99),(1,'cycles',-1),
                       (next(i for i,e in enumerate(original)if e.get('fetch_pc')==0x80010c8c),'frame',302),
                       (next(i for i,e in enumerate(original)if e.get('label')=='placement_builder'),'count',15)]
        for index,key,value in modifications:
            events=copy.deepcopy(original)
            events[index][key]=value
            with self.assertRaises(ValueError):verify_events(events)

if __name__=='__main__':
    unittest.main()
