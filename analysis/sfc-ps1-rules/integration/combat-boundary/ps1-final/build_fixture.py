# SPDX-License-Identifier: MIT
"""Read-only source audit and disposable PS1 boundary fixture builder.

Generated EXE/observations belong in private output. Never run retail entry.
"""
import argparse, hashlib, json, struct
from pathlib import Path
from model import tail, ordinary_postcore, SOUL, HOT_BLOOD, MERCY
import sfc_candidate
SOURCE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE=0x80010000
ENTRY=0x80160000
FRAME=0x801fe800
OUT=0x801e0000
INDEX=OUT+0x7000
RAW=0x801d0000
WEAPONS=RAW+0x2000
APILOT=RAW+0x3000
DPILOT=RAW+0x3100
EFFECT=RAW+0x3800
DEFENDER=RAW+0x4000
RESULT=0x8013c110
SFC_OUT=OUT+0x4000
SLICES=[('retained_damage_tail',0x8007bacc,0x8007bc0c),
        ('native_zero_helper',0x800b3e88,0x800b3e90),
        ('original_actual_postcore',0x80095284,0x80095760)]
ADAPTERS=[('barrier_neutral',0x80097cec),('half_special_neutral',0x80098140),('evasion_special_neutral',0x80098034)]
STAGES={'input':0x80095284,'after_spirit':0x800952d8,'after_critical':0x80095304,
        'after_defend':0x80095318,'after_special_gates':0x800955d0,
        'after_positive_minimum':0x800955e0,'after_mercy':0x80095664,'final_register':0x80095758}

def sha(b):return hashlib.sha256(b).hexdigest()
def require(p,msg):
    if not p:raise ValueError(msg)
def reject_aliases(inputs,outputs):
    for i,d in enumerate(map(Path,outputs)):
        for s in list(map(Path,inputs))+list(map(Path,outputs[:i])):
            require(d.resolve()!=s.resolve() and not (d.exists() and s.exists() and d.samefile(s)), 'Output aliases input or another output')

def cases():
    base=dict(core=651,prediction_half=0,weapon_bit9=0,defense_flags=0,current_hp=0,
              maximum_hp=65535,weapon_type=0,attacker_flags=0,result_flags=2,hp=1500,
              attacker_skill=100,defender_skill=100,actual_weapon_bit9=0,actual_defense_flags=0,direct_input=None)
    variants=[]
    for v in (0,1,9,10,11,19,20,21,64999,65000,65001,131071,531267):
        variants.append((f'tail_core_{v}',{'core':v,'hp':65535}))
    for v in (0,1,19,20,21,651,129999,130000,130001,531267):
        variants.append((f'tail_prediction_half_{v}',{'core':v,'prediction_half':128,'hp':65535}))
    variants += [('prediction_half_nonzero_byte',{'prediction_half':2}),
                 ('baseline_650',{'core':650}),('defend_odd_651',{'result_flags':0x22}),
                 ('critical_odd_651',{'result_flags':6}),('critical_then_defend_651',{'result_flags':0x26}),
                 ('prediction_then_critical_then_defend_651',{'prediction_half':128,'result_flags':0x26}),
                 ('soul',{'attacker_flags':SOUL,'hp':65535}),('hot_blood',{'attacker_flags':HOT_BLOOD,'hp':65535}),
                 ('soul_wins_both',{'attacker_flags':SOUL|HOT_BLOOD,'hp':65535}),
                 ('soul_critical_defend_odd',{'attacker_flags':SOUL,'result_flags':0x26,'hp':65535}),
                 ('hot_blood_critical_defend_odd',{'attacker_flags':HOT_BLOOD,'result_flags':0x26,'hp':65535}),
                 ('no_outer_65000_cap',{'core':65000,'attacker_flags':HOT_BLOOD,'hp':65535}),
                 ('ordinary_max_postcritical',{'core':65000,'attacker_flags':SOUL,'result_flags':6,'hp':65535}),
                 ('mode_30_not_defend',{'result_flags':0x32}),('mode_10_zeroes',{'result_flags':0x12}),
                 ('special_bits_80_zeroes',{'result_flags':0x82}),('special_bits_100_zeroes',{'result_flags':0x102}),
                 ('special_bits_180_not_zero',{'result_flags':0x182})]
    for v in (0,1,2,9,10,11,19,20,21):
        variants.append((f'direct_boundary_{v}',{'direct_input':v}))
        variants.append((f'direct_defend_boundary_{v}',{'direct_input':v,'result_flags':0x22}))
    for hp in (0,1,9,10,11,650,651,652):
        variants.append((f'hp_cap_{hp}',{'hp':hp}))
        variants.append((f'mercy_hp_{hp}',{'hp':hp,'attacker_flags':MERCY,'attacker_skill':101}))
    variants += [('mercy_equal_skill_no_effect',{'hp':650,'attacker_flags':MERCY}),
                 ('mercy_lower_skill_no_effect',{'hp':650,'attacker_flags':MERCY,'attacker_skill':99}),
                 ('mercy_exact_ten_remaining',{'hp':661,'attacker_flags':MERCY,'attacker_skill':101}),
                 ('mercy_eleven_remaining',{'hp':662,'attacker_flags':MERCY,'attacker_skill':101}),
                 ('mercy_does_not_raise_zero',{'direct_input':0,'hp':9,'attacker_flags':MERCY,'attacker_skill':101}),
                 ('tail_gap_500',{'weapon_bit9':1,'defense_flags':0x20,'current_hp':1000,'maximum_hp':1500}),
                 ('tail_gap_exact',{'weapon_bit9':1,'defense_flags':0x20,'current_hp':849,'maximum_hp':1500}),
                 ('tail_gap_9_min_ten',{'weapon_bit9':1,'defense_flags':0x20,'current_hp':1491,'maximum_hp':1500}),
                 ('tail_gap_zero_min_ten',{'weapon_bit9':1,'defense_flags':0x20,'current_hp':1500,'maximum_hp':1500}),
                 ('tail_negative_gap_min_ten',{'weapon_bit9':1,'defense_flags':0x20,'current_hp':1501,'maximum_hp':1500}),
                 ('tail_gap_requires_weapon_flag',{'defense_flags':0x20,'current_hp':1491,'maximum_hp':1500}),
                 ('tail_gap_requires_defender_flag',{'weapon_bit9':1,'current_hp':1491,'maximum_hp':1500}),
                 ('tail_zero_type_2',{'weapon_type':2,'defense_flags':0x80}),
                 ('tail_zero_type_255',{'weapon_type':255,'defense_flags':0x80}),
                 ('tail_zero_requires_type',{'weapon_type':1,'defense_flags':0x80}),
                 ('tail_zero_requires_flag',{'weapon_type':2}),
                 ('tail_zero_wins_gap_min',{'weapon_type':2,'weapon_bit9':1,'defense_flags':0xa0,'current_hp':1500,'maximum_hp':1500}),
                 ('actual_absorption_skips_hp_cap',{'actual_weapon_bit9':1,'actual_defense_flags':0x20,'hp':100}),
                 ('actual_absorption_u16_wrap',{'core':65000,'attacker_flags':SOUL,'result_flags':6,'actual_weapon_bit9':1,'actual_defense_flags':0x20,'hp':100})]
    result=[]
    for name,changes in variants:
        c=dict(base,**changes);c['name']=name
        c['expected_tail']=tail(**{k:c[k] for k in ('core','prediction_half','weapon_bit9','defense_flags','current_hp','maximum_hp','weapon_type')})
        inp=c['expected_tail'] if c['direct_input'] is None else c['direct_input']
        c['expected']=ordinary_postcore(inp,**{k:c[k] for k in ('attacker_flags','result_flags','hp','attacker_skill','defender_skill')},
            weapon_bit9=c['actual_weapon_bit9'],defense_flags=c['actual_defense_flags'],allow_absorption=True)
        result.append(c)
    require(len({c['name'] for c in result})==len(result),'Duplicate names')
    return result

def audit(source):
    b=Path(source).read_bytes();require(sha(b)==SOURCE_SHA,'Wrong source EXE SHA-256')
    require(b[:8]==b'PS-X EXE','Bad header')
    load,length=struct.unpack_from('<II',b,0x18)
    require(load==BASE and length==1228800 and len(b)==2048+length,'Wrong source layout')
    ranges=[]
    for name,start,end in SLICES:
        code=b[start-BASE+2048:end-BASE+2048];edges=[]
        for pc in range(start,end,4):
            w=struct.unpack_from('<I',code,pc-start)[0];op=w>>26
            if op in (2,3):dest=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
            elif op in (1,4,5,6,7):
                delta=w&65535;dest=pc+4+4*(delta-65536 if delta&32768 else delta)
            else:continue
            edges.append(dict(pc=hex(pc),target=hex(dest),kind='call' if op==3 else 'jump_or_branch'))
        ranges.append(dict(name=name,start=hex(start),end_exclusive=hex(end),bytes=len(code),sha256=sha(code),direct_edges=edges))
    return b,dict(source_sha256=SOURCE_SHA,source_bytes=len(b),slices=ranges,
        scope='Static hash-bound source ranges; direct edges are not a full reachability proof',
        exclusions=['8009534C linked-target builder not reached: link byte FF',
                    '80095460 barrier jump table not reached: neutral barrier adapter returns zero',
                    'Special helper implementations, hit/critical generation and natural callers excluded'])

def build(source,out):
    source,out=Path(source),Path(out)
    reject_aliases([source,Path(__file__),Path(__file__).with_name('model.py')],[out/n for n in ('probe.exe','probe-manifest.json','probe-cases.lua')])
    require(not out.exists() and not out.is_symlink(),'Use a fresh nonexistent output directory')
    b,evidence=audit(source);cc=cases();words=[]
    def emit(w):words.append(w)
    def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
    def addr(r,v):imm(15,r,0,(v&0xffffffff)>>16);imm(13,r,r,v&65535)
    def li(r,v):imm(13,r,0,v)
    def move(d,s):emit(s<<21|d<<11|33)
    def nop():emit(0)
    def call(pc):emit(3<<26|((pc>>2)&0x3ffffff));nop()
    def store(pc,val,width=43):addr(8,pc);addr(9,val);imm(width,9,8,0)
    def capture(dst,src,width=37):addr(8,src);imm(width,9,8,0);nop();addr(8,dst);imm(43,9,8,0)
    emit(0x40806000);nop();nop()
    return_pcs=[]
    for index,c in enumerate(cc):
        addr(29,FRAME)
        for offset in range(0,0x408,4):imm(43,0,29,offset)
        store(INDEX,index)
        # Tail ABI uses s3=sp+10 for weapon slot zero; no source data tables.
        for off,val,width in [(0x3d8,c['prediction_half'],40),(0x42,c['weapon_bit9']<<9,41),
                              (0x364,c['defense_flags'],43),(0x1d6,c['current_hp'],41),
                              (0x1da,c['maximum_hp'],41),(0x4e,c['weapon_type'],40)]:
            addr(8,val);imm(width,8,29,off)
        addr(17,c['core']);addr(18,0x51eb851f);addr(19,FRAME+0x10);li(20,0);li(21,1);li(30,0)
        ret=ENTRY+len(words)*4+20
        addr(31,ret);imm(43,31,29,0x404);emit(2<<26|((0x8007bacc>>2)&0x3ffffff));nop()
        require(ENTRY+len(words)*4==ret,'Tail return address failed')
        addr(8,OUT+index*16);imm(43,2,8,0)
        # Rebuild outer frame; original tail restores registers and increments SP.
        addr(29,FRAME)
        for offset in range(0,0x220,4):imm(43,0,29,offset)
        for offset in range(0,0x1b0,4):store(DEFENDER+offset,0)
        store(DEFENDER+0x16,c['hp'],41);store(DEFENDER+0x1a4,c['actual_defense_flags'])
        store(0x8013bd28,RAW);store(RAW+8,c['attacker_flags']);store(0x8013bffc,0,40);store(0x8013bffd,1,40)
        store(0x8013c0ac,0,40);store(0x8013c0ad,0,40)
        store(WEAPONS+0x32,c['actual_weapon_bit9']<<9,41)
        store(APILOT+0x12,c['attacker_skill'],41);store(DPILOT+0x12,c['defender_skill'],41)
        for off,value,width in [(0x1c8,255,40),(0x208,WEAPONS,43),(0x20c,APILOT,43),(0x214,DPILOT,43),(0x1fc,EFFECT,43)]:
            addr(8,value);imm(width,8,29,off)
        store(RESULT,c['result_flags'],41);store(RESULT+2,0xdead,41);store(RESULT+4,0xbeef,41);store(RESULT+6,0xa55a,41)
        addr(19,RESULT);li(21,0);li(23,1);addr(30,DEFENDER)
        # Feed the measured tail return through memory, except explicitly labelled direct boundary probes.
        if c['direct_input'] is None:
            addr(8,OUT+index*16);imm(35,2,8,0);nop()
        else:addr(2,c['direct_input'])
        # The slice includes JALs, so a return adapter loads this controlled RA slot.
        ret=ENTRY+len(words)*4+20
        addr(31,ret);imm(43,31,29,0x21c);emit(2<<26|((0x80095284>>2)&0x3ffffff));nop()
        require(ENTRY+len(words)*4==ret,'Outer return failed');return_pcs.append(ret)
        capture(OUT+index*16+4,RESULT+2);capture(OUT+index*16+8,RESULT+4);capture(OUT+index*16+12,RESULT)
    sfc_cases=sfc_candidate.make_cases();sfc_code=sfc_candidate.generate()
    sfc_returns=[]
    for index,c in enumerate(sfc_cases):
        addr(4,c['core']);addr(5,c['hp']);addr(6,c['hit']|c['defend']<<1|c['critical']<<2|c['heat']<<3)
        call(sfc_candidate.BASE);sfc_returns.append(ENTRY+len(words)*4)
        addr(8,SFC_OUT+index*8);imm(43,2,8,0);imm(43,3,8,4)
    done=ENTRY+len(words)*4;emit(2<<26|((done>>2)&0x3ffffff));nop()
    own=b''.join(struct.pack('<I',w) for w in words)
    require(ENTRY+len(own)<RAW,'Bootstrap overlaps data')
    payload=bytearray(ENTRY-BASE+len(own));payload[ENTRY-BASE:]=own
    for name,start,end in SLICES:payload[start-BASE:end-BASE]=b[start-BASE+2048:end-BASE+2048]
    payload[sfc_candidate.BASE-BASE:sfc_candidate.BASE-BASE+len(sfc_code)]=sfc_code
    # Self-authored neutral special adapters and controlled postcore return, outside copied ranges.
    for name,pc in ADAPTERS:payload[pc-BASE:pc-BASE+8]=struct.pack('<II',0x03e00008,0x00001021)
    payload[0x80095760-BASE:0x80095770-BASE]=struct.pack('<IIII',0x8fbf021c,0,0x03e00008,0)
    payload.extend(bytes((-len(payload))%2048));header=bytearray(2048);header[:8]=b'PS-X EXE'
    struct.pack_into('<IIII',header,0x10,ENTRY,0,BASE,len(payload));struct.pack_into('<II',header,0x30,FRAME,0)
    fixture=bytes(header)+payload
    manifest=dict(schema_version=1,source_sha256=SOURCE_SHA,source_audit=evidence,fixture_sha256=sha(fixture),
        model_sha256=sha(Path(__file__).with_name('model.py').read_bytes()),build_sha256=sha(Path(__file__).read_bytes()),
        bootstrap_sha256=sha(own),bootstrap_bytes=len(own),source_bytes_copied=sum(s['bytes'] for s in evidence['slices']),
        sfc_candidate=dict(address=hex(sfc_candidate.BASE),bytes=len(sfc_code),sha256=sha(sfc_code),source_sha256=sha(Path(sfc_candidate.__file__).read_bytes()),cases=sfc_cases),
        cases=cc,stages={k:hex(v) for k,v in STAGES.items()},adapters=[dict(name=n,address=hex(a),return_value=0) for n,a in ADAPTERS],
        retained_native_zero_helper=True,ordinary_specials_are_adapters=True,original_builders_executed=False,
        retail_entry_executed=False,game_disc_or_save_loaded=False,postcore_return_adapter=hex(0x80095760),
        entry=hex(ENTRY),done=hex(done),out=hex(OUT),index=hex(INDEX),result=hex(RESULT))
    identities=[(lo,hi) for _,lo,hi in SLICES]+[(a,a+8) for _,a in ADAPTERS]+[(0x80095760,0x80095770),(sfc_candidate.BASE,sfc_candidate.BASE+len(sfc_code)),(ENTRY,ENTRY+len(own))]
    cfg='return {done='+str(done)+',out='+str(OUT)+',index='+str(INDEX)+',result='+str(RESULT)+',count='+str(len(cc))+',stages={'
    cfg+=','.join(k+'='+str(v) for k,v in STAGES.items())+'},identity_ranges={'
    cfg+=','.join('{'+str(a)+','+str(b)+'}' for a,b in identities)+'},forbidden={'+str(0x8009534c)+','+str(0x80095460)+'},adapters={'
    cfg+=','.join('{name="'+n+'",pc='+str(a)+'}' for n,a in ADAPTERS)+'},sfc_count='+str(len(sfc_cases))+',sfc_out='+str(SFC_OUT)+',sfc_entry='+str(sfc_candidate.BASE)+',sfc_exit='+str(sfc_candidate.BASE+len(sfc_code)-8)+'}\n'
    require(sha(source.read_bytes())==SOURCE_SHA,'Source changed during build')
    out.mkdir(parents=True);(out/'probe.exe').write_bytes(fixture);(out/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(out/'probe-cases.lua').write_text(cfg)
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    m=build(a.source,a.output);print(json.dumps({k:m[k] for k in ('source_sha256','fixture_sha256','source_bytes_copied','bootstrap_bytes')}));print('cases:',len(m['cases']))
