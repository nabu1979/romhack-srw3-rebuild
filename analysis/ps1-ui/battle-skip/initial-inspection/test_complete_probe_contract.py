# SPDX-License-Identifier: MIT
"""Synthetic validator tests only. These bytes/events are never run in an emulator."""
from collections import Counter
import copy
import struct
import unittest
from summarize_probe import decode_state,validate_capture,validate_events


PCS={'prompt_input_entry':0x8006a72c,'prompt_input_return':0x8006ae70,
     'vm_handler_return':0x80069af4,'button_filter_entry':0x8006b64c,
     'button_filter_return':0x8006b7d0}


def synthetic_fixture(name):
    ram=bytearray(0x200000)
    for a,value in [(0x13bd34,0x8019ac28),(0x13bd3c,0x80170000),
                    (0x13bf78,0x80011d56),(0x13bf7c,0x51),(0x155800,73),(0x156cb8,512)]:
        struct.pack_into('<I',ram,a,value)
    ram[0x13c12c]=11;ram[0x170012]=1
    struct.pack_into('<H',ram,0x19ad4c,900);struct.pack_into('<H',ram,0x19aed2,800)
    baseline=decode_state(ram);events=[]
    def add(kind,frame,**values):
        e={'kind':kind,'frame':frame,'seq':len(events)+1,'pc':0x800fd000}
        e.update(values);events.append(e)
    add('observer_armed',0,snapshot_required=True)
    add('snapshot_restored',0,state=copy.deepcopy(baseline))
    add('raw_watch_contract',0,base=baseline['raw_pointer'],rows=256,stride=30,hp_offset=22)
    for frame in range(121):
        square=name=='square-once' and frame==30
        held=name=='square-once' and frame==31
        if name=='square-once' and frame in [30,32]:
            add('controller',frame,button='SQUARE',down=frame==30)
        if frame in [30,60,90,120]:add('sample',frame,state=copy.deepcopy(baseline))
        if frame==120:break
        labels=['prompt_input_entry','prompt_input_return','vm_handler_return']
        if square:labels+=['button_filter_entry','button_filter_return','vm_handler_return','vm_handler_return']
        vm=0
        for label in labels:
            state=copy.deepcopy(baseline)
            for k in ['pad_raw_edge','pad_mapped_edge']:state[k]=128 if square else 0
            for k in ['pad_raw_held','pad_mapped_held']:state[k]=128 if square or held else 0
            v0=0
            if label=='prompt_input_return':v0=0x5006 if square else 0
            if label.startswith('button_filter_'):
                state.update(script_parameter=0x80011da8,opcode=0x52)
                v0=7 if label=='button_filter_return' else 0
            if label=='vm_handler_return':
                if square:
                    pointer,opcode,v0=[(0x80011d56,0x51,0x5006),(0x80011da8,0x52,0x5007),(0x80011d53,0xa,0xd002)][vm]
                    state.update(script_parameter=pointer,opcode=opcode)
                vm+=1
            add('point',frame,label=label,pc=PCS[label],gpr={'v0':v0},state=state)
    counts=dict(Counter(e['label'] for e in events if e['kind']=='point'))
    add('slice_complete',120,writes=0,pending_after={},point_counts=counts,state=copy.deepcopy(baseline))
    capture={'width':320,'height':232,'bpp':0,'frame':120,'pc':events[-1]['pc'],'state':copy.deepcopy(baseline)}
    return events,ram,capture


def first(events,kind,label=None,frame=None):
    return next(e for e in events if e['kind']==kind and (label is None or e.get('label')==label)
                and (frame is None or e['frame']==frame))


class CompleteContractTests(unittest.TestCase):
    def test_both_complete_synthetic_controls(self):
        for name in ['no-input','square-once']:
            e,r,c=synthetic_fixture(name)
            validate_events(e,name);validate_capture(c,r,e[-1],120)

    def test_eight_review_regressions(self):
        mutations=[
            lambda e:e[-1].update(frame=119),
            lambda e:e[-1].update(writes=1),
            lambda e:e[-1].update(pending_after={'target':[1]}),
            lambda e:e[-1].update(point_counts={}),
            lambda e:first(e,'snapshot_restored').update(frame=119),
            lambda e:first(e,'point','vm_handler_return',30)['gpr'].update(v0=0),
            lambda e:first(e,'point','vm_handler_return',30)['state'].update(pad_raw_edge=0),
            lambda e:e.__setitem__(slice(None),[x for x in e if x['kind']!='sample']),
        ]
        for i,mutate in enumerate(mutations):
            events,_,_=synthetic_fixture('square-once');mutate(events)
            with self.subTest(case=i),self.assertRaises(ValueError):validate_events(events,'square-once')

    def test_coverage_lifecycle_route_and_release_mutations(self):
        mutations=[
            lambda e:first(e,'observer_armed').update(snapshot_required=False),
            lambda e:first(e,'raw_watch_contract').update(stride=31),
            lambda e:first(e,'point','prompt_input_entry',10).update(frame=11),
            lambda e:first(e,'point','prompt_input_entry',10).update(seq=1),
            lambda e:first(e,'sample',frame=60).update(frame=61),
            lambda e:first(e,'point','button_filter_return',30)['gpr'].update(v0=0x5007),
            lambda e:first(e,'point','vm_handler_return',30)['state'].update(script_parameter=0x80011da8),
            lambda e:first(e,'point','vm_handler_return',30)['state'].update(pad_mapped_held=0),
            lambda e:first(e,'point','vm_handler_return',31)['state'].update(script_parameter=0x80011da8),
            lambda e:first(e,'point','vm_handler_return',32)['state'].update(pad_raw_held=128),
            lambda e:first(e,'point','vm_handler_return',32)['state'].update(menu_row=1),
            lambda e:first(e,'point','vm_handler_return',32)['state']['result0'].update(d2=1),
            lambda e:e[-1]['state'].update(raw_hp0=899),
        ]
        for i,mutate in enumerate(mutations):
            events,_,_=synthetic_fixture('square-once');mutate(events)
            with self.subTest(case=i),self.assertRaises(ValueError):validate_events(events,'square-once')

    def test_capture_event_ram_consistency_mutations(self):
        events,ram,capture=synthetic_fixture('square-once')
        for key,value in [('frame',119),('pc',0),('width',321),('bpp',1)]:
            c=copy.deepcopy(capture);c[key]=value
            with self.subTest(field=key),self.assertRaises(ValueError):validate_capture(c,ram,events[-1],120)
        c=copy.deepcopy(capture);c['state']['raw_hp0']=899
        with self.assertRaises(ValueError):validate_capture(c,ram,events[-1],120)
        changed=bytearray(ram);changed[0x19ad4c]^=1
        with self.assertRaises(ValueError):validate_capture(capture,changed,events[-1],120)
        with self.assertRaises(ValueError):validate_capture(capture,ram[:-1],events[-1],120)


if __name__=='__main__':unittest.main()
