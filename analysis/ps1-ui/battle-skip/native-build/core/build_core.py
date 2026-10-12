# SPDX-License-Identifier: MIT
"""Build only self-authored core bytes and its loader/observer handoff contract.

This module never reads or patches media and never starts a game. RAM ownership,
wrapper loading, heap changes, hook installation and FlushCache are external
prerequisites, not actions performed by this builder.
"""
import hashlib
import json
from pathlib import Path
import struct

import relocatable_square as native

HERE=Path(__file__).resolve().parent
OWNER_BASE,OWNER_SIZE=0x801F6004,4096
STATE_BASE=OWNER_BASE+OWNER_SIZE-64
BOOT_SHA256='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
OLD_WORDS={
    0x8006A7A4:[0xA420C06C,0x02628025],
    0x80069AD4:[0x8F82028C,0],
    0x80069AF4:[0x00401821,0x10600093],
    0x800D5660:[0x3C068016,0x34C606AC],
    0x80069850:[0x3C028001,0x8C420614],
}
STATE_FIELDS=[
    (0,4,'magic','SQK1; publication/initialization marker'),
    (4,4,'phase','0 idle,1 prompt,2 decision,3 semantic,4 join,5 await,6 armed,7 active,8 diagnostic fault'),
    (8,4,'armed','Released square was seen in this eligible occurrence'),
    (12,4,'generation','Incremented on original VM root initialization'),
    (16,4,'owner_generation','Generation captured with the six-word prefix'),
    (20,4,'decision_sequence','Increased once for accepted fresh square'),
    (24,24,'owner_prefix','Six original VM return-stack words'),
    (48,4,'request_sequence','Accepted decision token; zeroed at consumption/clear'),
    (52,4,'fault_code','1 at diagnostic post-consumption failure'),
    (56,4,'reserved','Zero; no assigned runtime purpose'),
    (60,4,'canary','Observer-owned integrity check, not a runtime admission gate'),
]


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def initialized_state():
    result=bytearray(64)
    for offset,value in ((0,native.MAGIC),(12,1),(60,native.CANARY)):
        struct.pack_into('<I',result,offset,value)
    return bytes(result)


def validate_entry_stack(*,entry_sp,frame_bytes,owner_base,owner_size):
    """Observer/handoff precondition only; this does not insert a native guard."""
    need(type(entry_sp)is int and entry_sp%8==0,'Original o32 stack alignment')
    need(frame_bytes in (64,128),'Known partitioned core stack frame')
    begin=entry_sp-frame_bytes
    need(0x80000000<=begin<entry_sp<=0x80200000,'Current helper frame lies in main RAM')
    need(entry_sp<=owner_base or owner_base+owner_size<=begin,
         'The ABI stack exception must never overlap the dedicated core owner')
    return {'begin':begin,'end_exclusive':entry_sp,'bytes':frame_bytes}


def store_policy(g,owner_base,owner_size):
    """Enumerate every store PC; reject any new unclassified base register."""
    rows=[]
    for row in g['rows']:
        word=row['word'];op=word>>26
        if op not in (40,41,43):continue
        base=(word>>21)&31;offset=word&0xFFFF
        offset=offset-65536 if offset&0x8000 else offset
        width={40:1,41:2,43:4}[op]
        r={'pc':row['pc'],'width':width}
        if base==native.R['sp']:
            r.update(owner='current helper stack frame',address_kind='current_sp_plus_offset',
                     offset=offset,must_not_overlap=[owner_base,owner_base+owner_size],
                     requires='Actual entry SP and matching64/128B frame; no fixed stack address')
        elif base==native.R['at'] and offset==-0x3F94 and width==2:
            r.update(owner='original synthetic input consume',address_kind='exact',address=0x8013C06C,
                     requires='Original input hook establishes at=80140000; exactly the replayed clear')
        elif base==native.R['t5'] and offset==0 and width==4:
            r.update(owner='original VM argument pointer handoff',address_kind='exact',address=native.PARAM,
                     requires='Adapter only; original value restored before original subdispatcher return')
        elif base in (native.R['t0'],native.R['t1'],native.R['t2']) and width==4:
            r.update(owner='dedicated core state',address_kind='bounded',
                     begin=g['state_base'],end_exclusive=g['state_base']+64)
        else:raise ValueError('Unclassified generated store at'+hex(row['pc']))
        rows.append(r)
    need(rows and all(owner_base<=r['pc']<owner_base+owner_size for r in rows),
         'Store instructions themselves reside in the core owner')
    return rows


def build_core(*,code_base,state_base,owner_base,owner_size):
    for name,address in [('owner_base',owner_base),('owner_size',owner_size),
                         ('code_base',code_base),('state_base',state_base)]:
        need(type(address)is int,name+' must be an integer')
    need(owner_size==4096,'This handoff contract is exactly4096B')
    need(0x80000000<=owner_base and owner_base+owner_size<=0x80200000,
         'Candidate owner must be a bounded KSEG0 main-RAM interval')
    need(owner_base%4==0,'Word-aligned owner')
    g=native.generate(True,True,code_base=code_base,state_base=state_base)
    code=g['helper'];code_end=code_base+len(code);state_end=state_base+64
    need(len(code)==3908,'Reviewed partitioned/scheduled instruction budget')
    need(owner_base<=code_base<code_end<=owner_base+owner_size,'Code is contained by owner')
    need(owner_base<=state_base<state_end<=owner_base+owner_size,'State is contained by owner')
    need(code_end<=state_base or state_end<=code_base,'Code/state disjoint')
    payload=bytearray(owner_size)
    payload[code_base-owner_base:code_end-owner_base]=code
    occupied=sorted([(code_base,code_end,'code'),(state_base,state_end,'state')])
    padding=[];cursor=owner_base
    for begin,end,_ in occupied:
        if cursor<begin:padding.append({'begin':cursor,'end_exclusive':begin,'bytes':begin-cursor,'fill':0})
        cursor=end
    if cursor<owner_base+owner_size:
        padding.append({'begin':cursor,'end_exclusive':owner_base+owner_size,
                        'bytes':owner_base+owner_size-cursor,'fill':0})
    ready=bytearray(payload)
    ready[state_base-owner_base:state_end-owner_base]=initialized_state()
    hooks=[]
    for hook in g['hooks']:
        row=dict(hook,expected_original_words=OLD_WORDS[hook['site']],
                 entry_address=g['labels'][hook['entry']])
        need(((hook['site']+4)^row['entry_address'])&0xF0000000==0,'Hook jump region')
        hooks.append(row)
    policies=store_policy(g,owner_base,owner_size)
    manifest={
        'schema':'srw3-square-relocatable-core-handoff-v1',
        'variant':'partitioned_scheduled','code_bytes':len(code),'state_bytes':64,
        'owner':{'begin':owner_base,'end_exclusive':owner_base+owner_size,'bytes':owner_size,
                 'placement_safety_validated':False,'allocator_reservation_performed':False},
        'code':{'begin':code_base,'end_exclusive':code_end,'sha256':sha(code),
                'immutable_after_loader_copy':True},
        'state':{'begin':state_base,'end_exclusive':state_end,'loaded_fill':0,
                 'initial_zero_sha256':sha(bytes(64)),
                 'after_init_sha256':sha(initialized_state()),
                 'fields':[{'offset':o,'bytes':b,'name':n,'meaning':m} for o,b,n,m in STATE_FIELDS]},
        'padding':padding,'padding_total_bytes':sum(r['bytes'] for r in padding),
        'payload_sha256':sha(payload),'immediately_after_init_owner_sha256':sha(ready),
        'after_init_whole_owner_hash_is_not_a_runtime_constant':True,
        'entries':{k:g['labels'][k] for k in ('init_entry','input_entry','dispatch_entry',
                  'return_entry','reset_entry','adapter_entry','fault_stop')},
        'all_labels':g['labels'],'hooks':hooks,
        'expected_base_boot_sha256':BOOT_SHA256,
        'must_preserve_existing_hook_sites':[0x80069D30],
        'stack':dict(g['stack'],entry_stack_alignment=8,
                     own_frame_must_not_overlap_owner=True,
                     original_nested_callee_stack_must_be_checked_separately=True),
        'native_store_policy':policies,
        'external_callees':native.CALLEES,
        'allowed_core_store_categories':['dedicated64B state','current helper ABI stack frame',
            'original synthetic clear8013C06C,2B','temporary original VM argument8013BF78,4B'],
        'forbidden_direct_core_stores':['code','padding','raw HP','damage+2','RNG/seed/clock',
                                      'controller banks/remap','original VM return stack','callback table'],
        'original_callee_stores_are_separate_owners':True,
        'loader_prerequisites':[
            'Establish the whole4096B owner against heap allocation, stack high-water, fixed CPU/DMA writers and reset lifetime; not yet proven.',
            'Load/copy all4096B exactly and verify payload SHA256 before initialization; zero state and padding are part of the loaded contract.',
            'Verify the original words at all five hook sites and preserve the existing cache hook80069D30.',
            'Flush the instruction cache after all code/hook writes and before executing the affected instructions.',
            'Call init_entry with a valid incoming stack and return address; it needs64B of helper stack and preserves incoming GPR/HI/LO.',
            'No five-hook execution before init_entry returns and the immediate initialized-state/padding/code hashes are verified.',
            'Later BSS/heap initialization or wrapper teardown must neither overwrite the owner nor leave it allocatable.',
            'Observe only the supported normal pair first; stop on fault_stop before executing its diagnostic BREAK.',
        ],
        'source_sha256':{name:sha((HERE/name).read_bytes()) for name in ('relocatable_square.py','build_core.py')},
        'frozen_budget_source_sha256':json.loads((HERE/'provenance.json').read_text())['frozen_budget_sources'],
        'model_execution_only':True,'native_game_execution':False,'media_written':False,
        'loader_or_wrapper_implemented':False,
    }
    return {'payload':bytes(payload),'initialized_payload':bytes(ready),'generated':g,'manifest':manifest}


def candidate():
    return build_core(code_base=OWNER_BASE,state_base=STATE_BASE,
                      owner_base=OWNER_BASE,owner_size=OWNER_SIZE)


if __name__=='__main__':
    print(json.dumps(candidate()['manifest'],indent=2))
