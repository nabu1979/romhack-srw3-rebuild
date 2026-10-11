# SPDX-License-Identifier: MIT
"""Bounded private PS1 damage fixture. Original game inputs are read-only.

Only self-authored candidate/bootstrap and declared original-code slices are
loaded. Never publish the generated EXE. No retail entry, save or disc is run.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE.parents[2]
SOURCE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
CANDIDATE_SHA = '37b1eed12f7b0a7a138acb3cd7c5047c4c7052e60b92e6c578da7242e7cbd1df'
BASE, ENTRY, FRAME, OUT = 0x80010000, 0x80160000, 0x801fe800, 0x801e0000
INDEX, RAW, RESULT, DISPLAY, ACCUM = 0x801df000, 0x801d0000, 0x8013c110, 0x8015d948, 0x80157428
START, RESUME, END = 0x8007b994, 0x8007bacc, 0x8007bc0c
GUARD = 0xa55aa55a
REGS = 'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
SLICES = [('retained_damage_tail', RESUME, END, False),
          ('native_zero_return_helper', 0x800b3e88, 0x800b3e90, False),
          ('paired_result_stores', 0x80095758, 0x80095760, True),
          ('result_read_and_negative_delta', 0x8009598c, 0x800959ac, True),
          ('ordinary_raw_hp_commit', 0x80095a34, 0x80095a68, True),
          ('hp_presentation_step', 0x800d0c50, 0x800d0ce8, True)]
FLOW_FIELDS = ['returned_damage', 'produced_primary', 'produced_secondary', 'raw_before_display',
               'queued_damage', 'secondary_after_route', 'display_after_first_step', 'pending_after_first_step',
               'raw_after_first_step', 'display_after_drain', 'pending_after_drain', 'raw_before_commit',
               'raw_after_commit', 'primary_after_commit', 'secondary_after_commit',
               'display_after_extra_steps', 'raw_after_extra_steps', 'pending_after_extra_steps',
               'raw_guard_before', 'raw_guard_after', 'display_guard', 'result_guard',
               'queue_guard_before', 'queue_guard_after']
FLOW_OUT = OUT + 0x1000


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def import_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reject_aliases(inputs, outputs):
    for i, dst in enumerate(map(Path, outputs)):
        for src in list(map(Path, inputs)) + list(map(Path, outputs[:i])):
            if dst.resolve() == src.resolve() or (dst.exists() and src.exists() and dst.samefile(src)):
                raise ValueError('Refusing output alias to an input or another output')


def reference(c):
    bounds = {'weapon':65535, 'weapon_factor':100, 'pilot_byte':255, 'attack_morale':255,
              'attack_factor':120, 'armor':65535, 'defense_morale':255, 'defense_factor':120,
              'map_factor':255, 'selector':1, 'half':1}
    for name, cap in bounds.items():
        require(type(c[name]) is int and 0 <= c[name] <= cap, 'Input outside bounded domain: '+name)
    attack = (c['weapon']*c['weapon_factor']//100 + 10*c['pilot_byte'])*c['attack_morale']*c['attack_factor']
    defense = c['armor']*c['defense_morale']*c['defense_factor']
    core = (max(0, attack-defense)//10000)*c['map_factor']//100
    return core


def make_cases(pair):
    p = pair['sfc_prepared_core_input']
    require(p['pilot_attack_scaled'] % 10 == 0, 'SFC pilot input cannot fit attack-byte ABI exactly')
    base = dict(weapon=p['weapon_power'], weapon_factor=p['weapon_terrain_percent'],
                pilot_byte=p['pilot_attack_scaled']//10, attack_morale=p['attack_morale'],
                attack_factor=p['attack_terrain_percent'], armor=p['defense_value'],
                defense_morale=p['defense_morale'], defense_factor=p['defense_terrain_percent'],
                map_factor=p['tile_damage_percent'], selector=1, half=0)
    variants = [('paired_amuro_gundam_rifle_L8', {}), ('selector_zero', {'selector':0}),
                ('zero_attack', {'weapon':0,'pilot_byte':0}),
                ('equal_products', {'weapon':0,'pilot_byte':24}),
                ('defense_exceeds_attack', {'weapon':0,'pilot_byte':23}),
                ('weapon_factor_zero', {'weapon_factor':0}),
                ('attack_factor_zero', {'attack_factor':0}),
                ('defense_factor_zero', {'defense_factor':0}),
                ('map_factor_zero', {'map_factor':0}),
                ('truncation_70', {'weapon':553,'weapon_factor':70,'attack_morale':117,'attack_factor':80,
                                   'armor':241,'defense_morale':103,'defense_factor':60,'map_factor':73}),
                ('half_650', {'half':1}), ('half_odd_651', {'weapon':551,'half':1}),
                ('core_9_native_minimum', {'weapon':249,'pilot_byte':0}),
                ('core_10_native_minimum', {'weapon':250,'pilot_byte':0}),
                ('max_sfc_domain', {'weapon':2550,'pilot_byte':255,'attack_morale':200,'armor':0}),
                ('native_width_max_attack', {'weapon':65535,'pilot_byte':255,'attack_morale':255,
                    'attack_factor':120,'armor':0,'map_factor':255}),
                ('native_width_max_defense', {'weapon':0,'pilot_byte':0,'armor':65535,
                    'defense_morale':255,'defense_factor':120}),
                ('native_width_high_products', {'weapon':65535,'pilot_byte':255,'attack_morale':255,
                    'attack_factor':120,'armor':65535,'defense_morale':255,'defense_factor':120,'map_factor':255})]
    rng = random.Random(0x650)
    for n in range(24):
        variants.append((f'bounded_sfc_{n:02}', dict(weapon=rng.randrange(2551),weapon_factor=rng.choice([0,40,70,100]),
            pilot_byte=rng.randrange(256),attack_morale=rng.randrange(201),attack_factor=rng.choice([0,60,80,100]),
            armor=rng.randrange(3061),defense_morale=rng.randrange(201),defense_factor=rng.choice([0,60,80,100]),
            map_factor=rng.randrange(101),selector=n%2,half=n%3==0)))
    sfc = import_file('sfc_rules_runtime_reference', RULES/'sfc/sfc_rules.py')
    result=[]
    for name, changes in variants:
        c = dict(base, **changes); c['half']=int(c['half']); core = reference(c)
        sfc_domain = (c['weapon'] <=2550 and c['attack_morale']<=200 and c['attack_factor']<=100 and
                      c['armor']<=3060 and c['defense_morale']<=200 and c['defense_factor']<=100 and c['map_factor']<=100)
        independent = None
        if sfc_domain:
            inp = dict(p, pilot_attack_scaled=10*c['pilot_byte'], weapon_power=c['weapon'], weapon_terrain_percent=c['weapon_factor'],
                attack_morale=c['attack_morale'],attack_terrain_percent=c['attack_factor'],defense_value=c['armor'],
                defense_morale=c['defense_morale'],defense_terrain_percent=c['defense_factor'],tile_damage_percent=c['map_factor'])
            independent=sfc.combat_core(**inp)['damage_core']
            require(core==independent, 'Independent SFC model mismatch: '+name)
        result.append(dict(name=name, **c, expected_core=core, expected_tail=min(65000,max(10,core>>c['half'])),
                           independent_sfc_model=independent))
    require(result[0]['expected_core']==pair['expected_sfc_core']['damage_core']==650, 'Paired baseline mismatch')
    return result


def build(source, paired_input, output):
    source, paired_input, output = map(Path, [source, paired_input, output])
    outputs=[output/name for name in ('probe.exe','probe-manifest.json','probe-cases.lua')]
    design_path=HERE.parent/'connection-design/design_core.py'
    model_path=RULES/'sfc/sfc_rules.py'
    inputs=[source,paired_input,design_path,model_path,Path(__file__)]
    reject_aliases(inputs,outputs)
    require(not output.exists() and not output.is_symlink(), 'Use a fresh, nonexistent output directory')
    original=source.read_bytes(); pair_bytes=paired_input.read_bytes()
    require(sha(original)==SOURCE_SHA, 'Wrong source EXE SHA-256')
    require(original[:8]==b'PS-X EXE', 'Source is not PS-X EXE')
    load,length=struct.unpack_from('<II',original,0x18)
    require(load==BASE and len(original)==2048+length, 'Wrong source payload layout')
    pair=json.loads(pair_bytes); cases=make_cases(pair)
    candidate, rows, labels, active=import_file('isolated_candidate',design_path).generate()
    require(sha(candidate)==CANDIDATE_SHA and len(candidate)==RESUME-START and active==208, 'Candidate identity/size mismatch')
    require(not any((struct.unpack_from('<I',candidate,i)[0]>>26) in (40,41,42,43,46) for i in range(0,len(candidate),4)), 'Candidate contains a memory store')
    words=[]
    def emit(w): words.append(w)
    def imm(op,rt,rs,n): emit(op<<26|rs<<21|rt<<16|(n&65535))
    def addr(r,v): imm(15,r,0,v>>16);imm(13,r,r,v&65535)
    def li(r,v): imm(13,r,0,v)
    def nop():emit(0)
    def move(dst,src):emit(src<<21|dst<<11|33)
    def call(pc):emit(3<<26|((pc>>2)&0x3ffffff));nop()
    def store(pc,value,width=43):addr(8,pc);addr(9,value&0xffffffff);imm(width,9,8,0)
    def capture(field,address,width=37):
        addr(8,address);imm(width,9,8,0);nop();addr(8,FLOW_OUT+FLOW_FIELDS.index(field)*4);imm(43,9,8,0)
    def step():addr(5,DISPLAY);addr(6,RESULT);call(0x800d0c50)
    emit(0x40806000);nop();nop()
    return_pcs=[]
    for index,c in enumerate(cases):
        addr(29,FRAME);addr(8,GUARD)
        for offset in range(0,0x408,4):imm(43,8,29,offset)
        for off,val,width in [(0x40,c['weapon'],41),(0x42,c['selector']<<8,41),
            (0x37e+c['selector'],c['pilot_byte'],40),(0x37e+1-c['selector'],255-c['pilot_byte'],40),
            (0x379,c['attack_morale'],40),(0x3d0,c['attack_factor'],40),(0x1de,c['armor'],41),
            (0x3a9,c['defense_morale'],40),(0x3d1,c['defense_factor'],40),(0x3d8,c['half'],40),
            (0x364,0,43),(0x4e,0,40)]:
            li(8,val);imm(width,8,29,off)
        # Original epilogue requires the original frame's saved-register slots.
        for reg in range(16,24):
            addr(8,0x44000000+reg);imm(43,8,29,0x3e0+(reg-16)*4)
        addr(8,0x4400001e);imm(43,8,29,0x400)
        store(INDEX,index)
        # Seed all GPRs except zero/sp/ra, then specialize the actual ABI.
        for reg in list(range(1,29))+[30]:addr(reg,0x33000000+reg)
        li(16,c['weapon_factor']);addr(19,FRAME+0x10);li(20,0);li(23,c['map_factor'])
        ret=ENTRY+len(words)*4+20
        addr(31,ret);imm(43,31,29,0x404);emit(2<<26|((START>>2)&0x3ffffff));nop()
        require(ENTRY+len(words)*4==ret, 'Return PC calculation failed');return_pcs.append(ret)
        addr(8,OUT+index*4);imm(43,2,8,0)
        if index==0:
            # Preserve returned 650 as data, without loading a literal damage into the route.
            addr(8,FLOW_OUT);imm(43,2,8,0)
        addr(29,FRAME)
    # One downstream nonlethal flow, display completes before the raw HP commit.
    addr(29,FRAME);addr(28,0x8013bcf0)
    store(0x8013bd34,RAW);store(FRAME+0x1d0,0,40);store(RAW+0x100,0,40)
    for start,length in [(RAW,64),(DISPLAY,32),(RESULT,8),(ACCUM-8,24)]:
        for off in range(0,length,4):store(start+off,GUARD)
    store(RAW+0x16,1500,41);store(DISPLAY+0xe,1500,41);store(DISPLAY+0x10,1500,41)
    store(RESULT,2,41);store(ACCUM,0,41)
    addr(8,FLOW_OUT);imm(35,18,8,0);addr(19,RESULT);call(0x80095758)
    capture('produced_primary',RESULT+2);capture('produced_secondary',RESULT+4);capture('raw_before_display',RAW+0x16)
    # Self-authored ordinary routing adapter: consume +4 exactly once into queue.
    addr(8,RESULT+4);imm(37,9,8,0);addr(10,ACCUM);imm(41,9,10,0);imm(41,0,8,0)
    capture('queued_damage',ACCUM);capture('secondary_after_route',RESULT+4)
    step();capture('display_after_first_step',DISPLAY+0xe);capture('pending_after_first_step',ACCUM);capture('raw_after_first_step',RAW+0x16)
    for unused in range(40):step()
    capture('display_after_drain',DISPLAY+0xe);capture('pending_after_drain',ACCUM);capture('raw_before_commit',RAW+0x16)
    addr(3,RESULT);addr(4,RAW+0x100);call(0x8009598c);li(19,0);call(0x80095a34)
    capture('raw_after_commit',RAW+0x16);capture('primary_after_commit',RESULT+2);capture('secondary_after_commit',RESULT+4)
    for unused in range(4):step()
    capture('display_after_extra_steps',DISPLAY+0xe);capture('raw_after_extra_steps',RAW+0x16);capture('pending_after_extra_steps',ACCUM)
    for field,address,width in [('raw_guard_before',RAW+0x10,35),('raw_guard_after',RAW+0x18,35),
        ('display_guard',DISPLAY,35),('result_guard',RESULT+6,37),('queue_guard_before',ACCUM-4,35),('queue_guard_after',ACCUM+4,35)]:capture(field,address,width)
    done=ENTRY+len(words)*4;emit(2<<26|((done>>2)&0x3ffffff));nop()
    own=b''.join(struct.pack('<I',w) for w in words)
    require(ENTRY+len(own)<RAW, 'Bootstrap overlaps test data')
    payload=bytearray(ENTRY-BASE+len(own));payload[ENTRY-BASE:]=own;payload[START-BASE:RESUME-BASE]=candidate
    provenance=[];starts={s for _,s,_,_ in SLICES}
    for name,start,end,own_return in SLICES:
        code=original[start-BASE+2048:end-BASE+2048];payload[start-BASE:end-BASE]=code
        if own_return:payload[end-BASE:end-BASE+8]=struct.pack('<II',0x03e00008,0)
        require(payload[start-BASE:end-BASE]==code, 'Original copied slice changed')
        transfers=[]
        for pc in range(start,end,4):
            word=struct.unpack_from('<I',code,pc-start)[0];op=word>>26
            if op in (1,4,5,6,7):
                delta=word&65535;delta=delta-65536 if delta&32768 else delta;target=pc+4+delta*4
            elif op in (2,3):target=((pc+4)&0xf0000000)|((word&0x3ffffff)<<2)
            else:continue
            require(start<=target<end or (own_return and target==end) or target in starts, 'Original slice escapes declared copied spans')
            transfers.append(dict(pc=hex(pc),target=hex(target)))
        provenance.append(dict(name=name,start=hex(start),end_exclusive=hex(end),bytes=len(code),sha256=sha(code),
                               copied_byte_identical=True,own_return_outside=hex(end) if own_return else None,transfers=transfers))
    payload.extend(bytes((-len(payload))%2048));header=bytearray(2048);header[:8]=b'PS-X EXE'
    struct.pack_into('<IIII',header,0x10,ENTRY,0,BASE,len(payload));struct.pack_into('<II',header,0x30,FRAME,0)
    fixture=bytes(header)+payload
    manifest=dict(schema_version=1,source_sha256=sha(original),paired_input_sha256=sha(pair_bytes),candidate_sha256=sha(candidate),
        fixture_sha256=sha(fixture),design_source_sha256=sha(design_path.read_bytes()),sfc_model_source_sha256=sha(model_path.read_bytes()),bootstrap_sha256=sha(own),bootstrap_bytes=len(own),active_candidate_bytes=active,
        source_bytes_copied=sum(s['bytes'] for s in provenance),slices=provenance,entry=hex(ENTRY),done=hex(done),
        start=hex(START),resume=hex(RESUME),frame=hex(FRAME),frame_bytes=0x408,out=hex(OUT),index=hex(INDEX),
        flow_out=hex(FLOW_OUT),flow_fields=FLOW_FIELDS,cases=cases,return_pcs=[hex(v) for v in return_pcs],
        clobbered_gprs=['v0','v1','a0','t0','t1','s1','s2'],original_boot_entry_executed=False,
        original_builders_executed=False,game_save_or_disc_loaded=False,existing_card_or_snapshot_loaded=False,fresh_blank_cards_may_be_created=True,fixture_has_full_original_payload=False,
        ordinary_queue_routing='Self-authored +4 load, queue write and +4 clear; not natural game producer chain')
    require(source.read_bytes()==original and paired_input.read_bytes()==pair_bytes, 'Input changed during build')
    output.mkdir(parents=True)
    (output/'probe.exe').write_bytes(fixture);(output/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    lua='return {done='+str(done)+',start='+str(START)+',resume='+str(RESUME)+',frame='+str(FRAME)+',out='+str(OUT)+',index='+str(INDEX)+',flow_out='+str(FLOW_OUT)+',count='+str(len(cases))+',flow_fields={'
    lua+=','.join(repr(x) for x in FLOW_FIELDS)+'},identity_ranges={{'+str(START)+','+str(RESUME)+'},'+','.join('{'+str(start)+','+str(end)+'}' for _,start,end,_ in SLICES)+'}}\n';(output/'probe-cases.lua').write_text(lua)
    return dict(cases=len(cases),sfc_model_cases=sum(c['independent_sfc_model'] is not None for c in cases),done=hex(done),fixture_sha256=sha(fixture),source_bytes_copied=manifest['source_bytes_copied'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('paired_input',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();print(json.dumps(build(a.source,a.paired_input,a.output),indent=2))
