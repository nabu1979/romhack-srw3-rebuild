# SPDX-License-Identifier: MIT
"""Read-only, hash-bound shared-consumer audit. Never patches or runs game code."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, struct, sys

SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE=0x80010000
START=0x8007B598
SPLICE=0x8007B994
RESUME=0x8007BACC
CALLS=[0x8007c694,0x8008d5a0,0x80093f04,0x8009402c,0x8009527c]
# Short consumer anchors are checked along with hashes of their encompassing ranges.
GATES={
 0x8007b598:'addiu sp, sp, -1032',0x8007b59c:'andi t0, a0, 0x80',
 0x8007b5a4:'andi fp, a0, 0x7f',0x8007b5b0:'andi a0, a1, 0x7f',
 0x8007b5bc:'andi a1, a1, 0x80',0x8007b5e0:'sb t0, 984(sp)',
 0x8007b990:'addu s3, v1, v0',0x8007bacc:'lbu t0, 984(sp)',
 0x8007badc:'sra s1, s1, 1',0x8007bae0:'jal 0x800b3e88',
 0x8007baec:'jal 0x800b3e88',0x8007bb14:'mult v1, s2',
 0x8007bb3c:'beq v0, zero, 0x8007bb78',0x8007bb70:'subu s1, v1, a0',
 0x8007bbb4:'addu s1, zero, zero',0x8007bbb8:'bne v0, zero, 0x8007bbd8',
 0x8007bbbc:'addiu v0, zero, 10',0x8007bbc0:'ori v0, zero, 0xfde8',
 0x8007bbd4:'addu v0, s1, zero',0x8007bc00:'addiu sp, sp, 1032',
 0x8007bc04:'jr ra',0x800b3e88:'jr ra',0x800b3e8c:'addu v0, zero, zero',
 0x8007c65c:'ori s0, a0, 0x80',0x8007c680:'jal 0x8007b17c',
 0x8007c694:'jal 0x8007b598',0x8007c698:'addu s0, v0, zero',
 0x8007c6ac:'addu v1, v0, zero',0x8007c6b0:'sltu v0, v1, a1',
 0x8007c6bc:'sltiu v0, a0, 76',0x8007c6c4:'sltiu v0, a0, 65',
 0x8007c6e8:'divu v0, a1',0x8007c700:'sltiu v0, v0, 71',
 0x8008cad4:'jal 0x8008cc18',0x8008cc18:'addiu sp, sp, -704',
 0x8008d51c:'addu v0, v0, s5',0x8008d528:'sll s1, v0, 2',
 0x8008d530:'lbu v0, 1024(v1)',0x8008d540:'sb s2, 4(v1)',
 0x8008d558:'beq v1, v0, 0x8008d5dc',0x8008d56c:'jal 0x8007b17c',
 0x8008d594:'sb v0, 7(v1)',0x8008d5a0:'jal 0x8007b598',
 0x8008d5a4:'addu a2, s5, zero',0x8008d5c8:'lw v1, 0(a0)',
 0x8008d5cc:'sll v0, v0, 1',0x8008d5d0:'andi v1, v1, 0x1',
 0x8008d5d4:'or v1, v1, v0',0x8008d5d8:'sw v1, 0(a0)',
 0x8007c40c:'lw t8, -17032(t8)',0x8007c56c:'lw v1, 0(v0)',
 0x8007c570:'lbu a3, 7(v0)',0x8007c578:'srl v1, v1, 1',
 0x8007c5a8:'sltu v0, v1, t1',0x8007c5d4:'addu s2, t0, zero',
 0x8007c5dc:'addu t1, v1, zero',
 0x80093f04:'jal 0x8007b598',0x80093f20:'sltu v0, v0, v1',
 0x8009402c:'jal 0x8007b598',0x80094048:'sltu v0, v0, v1',
 0x80095260:'ori a1, a1, 0x80',0x8009527c:'jal 0x8007b598',
 0x80095284:'addu s2, v0, zero',0x80095314:'srl s2, s2, 1',
 0x80095758:'sh s2, 4(s3)',0x8009575c:'sh s2, 2(s3)',
 0x8009b6e4:'jal 0x8007b17c',
}
RANGES=[('damage_prefix',START,SPLICE),('preserved_tail',RESUME,0x8007bc0c),
 ('zero_helper',0x800b3e88,0x800b3e90),('choice',0x8007c654,0x8007c730),
 ('packed_record_producer',0x8008d51c,0x8008d644),('packed_record_selector',0x8007c524,0x8007c610),
 ('policy_mode1',0x80093ed0,0x80093f58),('policy_mode2',0x80093ff8,0x800940a8),
 ('result_input_and_modifiers',0x80095248,0x80095318),('result_store',0x80095758,0x80095760),
 ('visible_forecast',0x8009b248,0x8009b76c)]

def load_image(path):
    b=Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError('Wrong original image identity')
    if b[:8]!=b'PS-X EXE':raise ValueError('Wrong EXE magic')
    base,n=struct.unpack_from('<II',b,0x18)
    if base!=BASE or n!=1228800 or len(b)!=n+2048:raise ValueError('Unexpected payload layout')
    return b,n

def word(b,pc):return struct.unpack_from('<I',b,pc-BASE+2048)[0]
def target(w,pc):
    op=w>>26
    if op in (2,3):return ((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
    if op in (4,5,6,7) or (op==1 and ((w>>16)&31) in (0,1,16,17)):
        n=w&65535
        return pc+4+4*(n-65536 if n&32768 else n)
    return None

def prefix_reachability(b):
    # Conditional branches are both explored; ordinary calls are assumed to return.
    # This does not simulate execution, branch values, callee effects, faults or interrupts.
    pending=[START];seen=set();ends=set();calls=[]
    while pending:
        pc=pending.pop()
        if pc==SPLICE:ends.add(pc);continue
        if pc in seen:continue
        if not START<=pc<SPLICE:raise ValueError(f'Unexpected prefix exit {pc:x}')
        seen.add(pc);w=word(b,pc);op=w>>26;t=target(w,pc)
        if op==3:
            calls.append((pc,t));seen.add(pc+4);pending.append(pc+8)
        elif op==2:
            seen.add(pc+4);pending.append(t)
        elif op in (1,4,5,6,7):
            seen.add(pc+4);pending.extend([t,pc+8])
        elif op==0 and (w&63) in (8,9):raise ValueError('Unexpected indirect prefix transfer')
        else:pending.append(pc+4)
    if ends!={SPLICE}:raise ValueError('Prefix does not converge on splice')
    return {'reachable_instruction_addresses':len(seen),'exit_addresses':[hex(x) for x in sorted(ends)],
            'callee_calls':[{'site':hex(p),'target':hex(t)} for p,t in calls],
            'assumption':'Both conditional directions explored; external callees return normally. Static CFG only.'}

def run(exe,analysis_root,pair_path,design_path):
    b,n=load_image(exe)
    sys.path.insert(0,str(Path(analysis_root)/'ps1/scripts'))
    from mips_scan import decode
    for pc,expected in GATES.items():
        actual=decode(word(b,pc),pc)
        if actual!=expected:raise ValueError(f'Anchor mismatch at {pc:x}: {actual}')
    direct=[];interior=[];literal=[]
    for pc in range(BASE,BASE+n,4):
        w=word(b,pc);t=target(w,pc)
        if w>>26 in (2,3) and t==START:direct.append(pc)
        if t is not None and SPLICE<=t<RESUME and not SPLICE<=pc<RESUME:interior.append((pc,t))
        if w==START:literal.append(pc)
    if direct!=CALLS or interior:raise ValueError('Direct-consumer scan changed')
    spec=importlib.util.spec_from_file_location('bounded_design',design_path)
    d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
    pair=json.loads(Path(pair_path).read_text());p=pair['sfc_prepared_core_input']
    core=d.native_input_model(weapon=p['weapon_power'],weapon_factor=p['weapon_terrain_percent'],
       pilot_byte=pair['sfc_data_for_both_sides']['attack'],attack_morale=p['attack_morale'],
       attack_factor=p['attack_terrain_percent'],armor=p['defense_value'],
       defense_morale=p['defense_morale'],defense_factor=p['defense_terrain_percent'],map_factor=p['tile_damage_percent'])
    if core!=650 or core!=pair['expected_sfc_core']['damage_core']:raise ValueError('Paired core changed')
    visible=[hex(pc) for pc in range(0x8009b248,0x8009b76c,4) if word(b,pc)>>26==3 and target(word(b,pc),pc)==START]
    return {'schema_version':1,'source_sha256':SHA,'source_bytes':len(b),'instruction_gates':len(GATES),
       'direct_j_jal_calls':[hex(x) for x in direct],'outside_direct_entries_to_splice':interior,
       'aligned_literal_pointers_to_routine':literal,'prefix_cfg':prefix_reachability(b),
       'visible_forecast_direct_damage_calls':visible,
       'range_hashes':[{'role':name,'start':hex(lo),'end_exclusive':hex(hi),
                       'sha256':hashlib.sha256(b[lo-BASE+2048:hi-BASE+2048]).hexdigest()} for name,lo,hi in RANGES],
       'pair':{'case_id':pair['case_id'],'fixture_sha256':hashlib.sha256(Path(pair_path).read_bytes()).hexdigest(),
               'prepared_core':core,'conditional_ordinary_tail_no_half':650,'conditional_ordinary_tail_half':325,
               'conditional_packed_no_half_words':[1300,1301],
               'warning':'Python arithmetic only. These conditional base returns are not final damage, a natural caller input, an actual policy outcome or CPU observations. Current HP and PS1 hit results are not set by this fixture.'},
       'design_audit':d.audit(),'source_sha256_after':hashlib.sha256(Path(exe).read_bytes()).hexdigest(),
       'scope':'Static original EXE inspection and Python arithmetic; no emulator, game patch, snapshot write, original write or GitHub write.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('--analysis-root',required=True)
    p.add_argument('--pair',required=True);p.add_argument('--design',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    output=Path(a.output)
    if output.exists() or output.is_symlink():raise ValueError('Output must be a new file; existing paths/symlinks rejected')
    if not output.resolve().parent.is_dir():raise ValueError('Output parent must exist')
    result=run(a.exe,a.analysis_root,a.pair,a.design)
    if result['source_sha256_after']!=SHA:raise ValueError('Original source changed')
    with output.open('x') as f:f.write(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
