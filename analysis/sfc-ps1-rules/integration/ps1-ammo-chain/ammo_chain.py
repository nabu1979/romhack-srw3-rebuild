"""Bounded PS1 ammo mapping, resource gates and decrement, host-only models.
No full eligibility, native output, game execution or original-input writes.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import importlib.util
import json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]

def need(ok, why):
    if not ok: raise ValueError(why)

def uint(value, bits):
    need(type(value) is int and 0 <= value < 1 << bits, f'uint{bits} required')
    return value

def mapped_index(group_byte):
    uint(group_byte, 8)
    need(group_byte & 0xC0 == 0, 'Conditional mount not modeled')
    need(group_byte <= 18, 'Outside bounded 18-count domain')
    return group_byte - 1 if group_byte else 255

def capacity_word(previous, source_count):
    return (uint(previous,16) & 0x801F) | (uint(source_count,8) << 5)

def capacity_read(word):
    return (uint(word,16) >> 5) & 1023

def initialize_count(index, word, initialization_requested):
    mapping(index); uint(word,16)
    need(type(initialization_requested) is bool, 'Explicit initialization mode required')
    write = initialization_requested and index != 255
    return {'written':write, 'value':(word >> 5)&255 if write else None}

def mapping(value):
    uint(value,8); need(value < 18 or value == 255, 'Unresolved ammo mapping')
    return value

def current_count(value, index):
    mapping(index)
    if index == 255:
        need(value is None, 'Unmanaged weapon has no count byte in this model')
    else:
        uint(value,8)

def ammo_relative_offset(unit_index, index):
    uint(unit_index,8); need(unit_index < 74, 'Outside observed unit domain')
    mapping(index)
    return None if index == 255 else 266 + 18*unit_index + index

def resource_gate(flags, reasons, index, count, en, cost):
    """8008C9A0..8008CA64 after entry gates. Adds flags; never clears prior denial.
    Entering this slice and all other qualification/range checks remain external.
    """
    uint(flags,16); uint(reasons,8); current_count(count,index)
    uint(en,16); uint(cost,16)
    if index != 255 and count == 0: flags |= 4096; reasons |= 1
    if en < cost: flags |= 4096; reasons |= 2
    return {'flags':flags, 'reasons':reasons, 'full_weapon_usable':None}

def consume(index, count, en, base_cost, weapon_argument):
    """80079FC4..8007A0CC store effects only, for slot0..17 with optional bit80.
    Passing the ordinary count gate is not assumed or enforced by this helper.
    """
    current_count(count,index); uint(en,16); uint(base_cost,16); uint(weapon_argument,8)
    need(weapon_argument & 127 < 18, 'Outside selected slot domain')
    writes_count = index != 255
    writes_en = weapon_argument & 128 == 0
    return {'count': (count-1)&255 if writes_count else None,
            'en': (en-base_cost)&65535 if writes_en else en,
            'count_written':writes_count, 'en_written':writes_en}

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    out=importlib.util.module_from_spec(spec); spec.loader.exec_module(out); return out

def verify_pins():
    rows=json.loads((HERE/'source-pins.json').read_text())['sources']
    for row in rows:
        data=(REPO/row['path']).read_bytes()
        need(hashlib.sha256(data).hexdigest()==row['sha256'],'Saved source hash changed')
        need(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['git_blob_sha'],'Saved Git blob changed')
    return len(rows)

SPANS={
 'capacity_pack':(0x800B8718,0x800B8730),
 'capacity_reader':(0x80079EAC,0x80079EC8),
 'mount_builder':(0x800B81A4,0x800B84B8),
 'mapping_wrapper':(0x8007CC54,0x8007CD28),
 'list_pointer_helper':(0x800B61D4,0x800B627C),
 'count_initializer':(0x80079F0C,0x80079FC4),
 'consume_helper':(0x80079FC4,0x8007A0D0),
 'resource_gate':(0x8008C9A0,0x8008CA64),
 'commit_call':(0x80095A68,0x80095AA0),
}
ANCHORS={
 0x800B8718:'lbu v1, 12(s3)', 0x800B8720:'sll v1, v1, 5',
 0x800B8724:'andi v0, v0, 0x801f',0x800B872C:'sh v0, 52(s0)',
 0x80079EAC:'lhu v0, 52(s1)',0x80079EB4:'srl v0, v0, 5',
 0x80079EC0:'andi v0, v0, 0x3ff',
 0x800B81E4:'addiu v1, zero, 255',0x800B81E8:'addiu s7, zero, 17',
 0x800B81F0:'sb v1, 0(v0)',0x800B8200:'andi v0, s0, 0x80',
 0x800B8220:'andi s0, s0, 0x7f',0x800B828C:'srl s5, v0, 11',
 0x800B829C:'andi s6, v0, 0x3f',0x800B83CC:'beq t0, zero, 0x800b840c',
 0x800B83F0:'lw v1, -17092(v1)',0x800B8404:'srl v0, v0, 5',
 0x800B8408:'sb v0, 265(v1)',0x800B841C:'beq s6, zero, 0x800b842c',
 0x800B8424:'addiu v0, s6, -1',0x800B8428:'sb v0, 0(v1)',
 0x8007CC88:'lw a0, 5208(a0)',0x8007CCA8:'jal 0x800697bc',
 0x8007CCB8:'addiu a1, v0, 38',0x8007CD00:'addu a2, s1, zero',
 0x8007CD04:'jal 0x800b81a4',0x8007CD08:'addu a3, s2, zero',
 0x800B6274:'jr ra',0x800B6278:'addiu v0, a1, 8',
 0x80079F74:'beq v0, t0, 0x80079f9c',0x80079F88:'lhu v1, 52(s1)',
 0x80079F94:'srl v1, v1, 5',0x80079F98:'sb v1, 266(v0)',
 0x80079FD4:'andi s4, s1, 0x80',0x80079FD8:'andi s1, s1, 0x7f',
 0x80079FE0:'andi s2, a0, 0x7f',0x8007A01C:'jal 0x8007cc54',
 0x8007A034:'beq v1, v0, 0x8007a06c',0x8007A044:'lw v0, -17092(v0)',
 0x8007A054:'addiu v1, v1, 266',0x8007A064:'addiu v0, v0, -1',
 0x8007A068:'sb v0, 0(v1)',0x8007A06C:'bne s4, zero, 0x8007a0ac',
 0x8007A09C:'lhu a0, 70(a0)',0x8007A0A4:'subu v0, v0, a0',
 0x8007A0A8:'sh v0, 24(v1)',0x8008C9B0:'beq v1, v0, 0x8008ca1c',
 0x8008C9E0:'lbu v0, 266(v0)',0x8008C9E8:'bne v0, zero, 0x8008ca1c',
 0x8008CA08:'ori v1, v1, 0x1',0x8008CA14:'ori a0, a0, 0x1000',
 0x8008CA18:'sh a0, 50(v0)',0x8008CA38:'sltu v0, v0, v1',
 0x8008CA3C:'beq v0, zero, 0x8008ca64',0x8008CA54:'ori v1, v1, 0x2',
 0x80095A84:'sltiu v0, v0, 3',0x80095A88:'bne v0, zero, 0x80095bc0',
 0x80095A94:'jal 0x80079fc4',0x80095A98:'ori a1, a1, 0x80',
}

def inspect(exe_path):
    verify_pins()
    tables=module('bounded_source',HERE.parent/'amuro-space-table/space_table.py')
    decoder=module('word_decoder',REPO/'analysis/sfc-ps1-rules/ps1/scripts/mips_scan.py')
    path=Path(exe_path);data=path.read_bytes();src=tables.Source(data,'ps1')
    for pc,want in ANCHORS.items():
        need(decoder.decode(tables.read(data,src.address(pc),4),pc)==want,f'Instruction gate {pc:08x}')
    robot,_=src.record('robot',1);samples=[]
    for slot,(sid,pid,name) in enumerate(tables.MATCHES):
        offset,_=src.record('weapon',pid);mount_at=robot+48+4*slot
        word=tables.read(data,mount_at,2);group=data[mount_at+2];cond=data[mount_at+3]
        need(word&2047==pid and word>>11==slot and cond==0,'Selected mount mismatch')
        count=data[offset+12];en=tables.read(data,offset+13,2)
        samples.append({'weapon_id':pid,'name':name,'source_count_offset':'0x0c','base_capacity':count,
         'base_en_cost':en,'record_file':hex(offset),'mount_word':hex(word),'mount_group_byte':group,
         'weapon_slot':slot,'mapped_ammo_index':mapped_index(group),'natural_current_count':None,
         'full_weapon_usable':None,'total_battle_en_cost':None})
    need([x['base_capacity'] for x in samples]==[0,10,5],'Selected capacity mismatch')
    need([x['mapped_ammo_index'] for x in samples]==[255,0,1],'Selected mapping mismatch')
    need(hashlib.sha256(path.read_bytes()).hexdigest()==hashlib.sha256(data).hexdigest(),'Original changed')
    return {'schema_version':1,'exe_sha256':hashlib.sha256(data).hexdigest(),'source_unchanged':True,
      'instruction_gate_count':len(ANCHORS),'selected_weapons':samples,
      'spans':{k:{'start':hex(a),'end_exclusive':hex(z),'sha256':hashlib.sha256(data[src.address(a):src.address(z)]).hexdigest()} for k,(a,z) in SPANS.items()},
      'storage':{'base_pointer_cell':'0x8013bd3c','relative_address':'266 + 18*unit_index + mapped_index',
                 'count_width':1,'unmanaged_mapping':255,'effective_weapon_capacity_halfword_offset':'0x08',
                 'effective_capacity_reader':'(halfword >> 5) & 0x3ff','source_inserted_bits':'5..12 (u8 source)',
                 'weapon_stride':20,'slot_map_length':18},
      'conditions':{'selected_mounts':'No conditional flags; groups0/1/2 map to255/0/1',
                    'mount_builder_initialization':'input unit argument bit80; mapping-only call does not request this',
                    'resource_gate':'Within reached gate: mapped count0 adds denied bit1000/reason1; insufficient EN reason2',
                    'consumption':'Mapped count subtract1 wraps to u8; no local zero clamp',
                    'commit_helper_call':'FB/FC/FD skipped at local call gate; other selected slot OR80 suppresses helper EN write'},
      'not_established':['All caller paths and exactly-once consumption','Natural active unit and resource state',
                         'All eligibility/range/target conditions and cancelled battles','All special resource contributions',
                         'Final capacity after every modifier','Native resource adapter'],
      'new_game_execution':False,'new_cpu_execution':False,'resource_adapter_ready':False}

def assess_hp_contract():
    """Inspect existing self-written contract only; do not modify or invoke it."""
    verify_pins();path=HERE.parent/'shadow-handoff/handoff.py';tree=ast.parse(path.read_text())
    unresolved=None;fields=None
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='UNRESOLVED_NATIVE' for t in node.targets): unresolved=ast.literal_eval(node.value)
        if isinstance(node,ast.ClassDef) and node.name=='ShadowState': fields=[n.target.id for n in node.body if isinstance(n,ast.AnnAssign)]
    need('en_ammo_sp_morale_consumption' in (unresolved or ()),'Existing consumption block unexpectedly removed')
    need(fields==['revision','hp','applied_exchange_ids'],'Existing HP-only state changed')
    return {'existing_state_fields':fields,'consumption_still_unresolved':True,
            'can_add_independent_synthetic_resource_projection':True,'can_enable_native_or_integrated_resource_commit':False,
            'missing':['Natural actor/slot mapping and current resources','Complete SFC cost/action rules',
                       'Action-qualified exactly-once consume boundary including miss/cancel',
                       'Explicit ownership avoiding existing PS1 EN/count double application',
                       'SP/morale/flags/events/save and other existing native blockers'],
            'existing_hp_contract_modified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    out=inspect(a.exe)
    with Path(a.output).open('x',encoding='utf-8') as f: f.write(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
