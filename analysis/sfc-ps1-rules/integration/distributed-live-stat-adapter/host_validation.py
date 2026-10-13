# SPDX-License-Identifier: MIT
"""Finite opaque-helper integration of the distributed diagnostic, host only."""
import copy,json,random,struct,sys
from pathlib import Path
import generate_candidate as gen
PREVIOUS=Path(gen.OLD).parent/'live-stat-adapter'
prior=gen.load_module(PREVIOUS/'host_validation.py','distributed_prior_host')
whole=prior.whole
HOST_ORIGIN=prior.HOST_ORIGIN
RAW=gen.private_file('resource-natural-battle/battle24-start-one-battle/initial.ram').read_bytes()
gen.require(gen.sha(RAW)==gen.RAM_SHA,'RAM identity mismatch')

class TemporalMutationMachine(whole.WholeMachine):
    def helper(self,address):
        super().helper(address)
        if address==0x800B3E90 and self.helper_counts[address]==1:
            # Exactly one negative control: preserve callee registers while
            # invalidating a raw field after the early profile check.
            self.mem.put(0x8019a724+2,5,1,'opaque_helper_temporal_negative')

def setup(case,g):
    regs,mem=whole.fixture(case)
    for addr,n in [(0x8013bd28,20),(0x8019a218,2048),(0x8019a6b8,0x390),(0x8019ac28,0x780)]:
        for i,value in enumerate(RAW[addr-0x80000000:addr-0x80000000+n]):mem.put(addr+i,value,1)
    gl,el=case.get('levels',(2,4));c=case['core'];side=case['side']
    mem.put(0x8019a724+2,gl,1);mem.put(0x8019a7c0+2,el,1)
    mem.put(0x8019a724+9,c['attack_morale'] if side else c['defense_morale'],1)
    mem.put(0x8019a7c0+9,c['defense_morale'] if side else c['attack_morale'],1)
    mem.put(whole.MAP_BASE+20*64+3,24,1)
    for i,value in enumerate(g['table_bytes']):mem.put(g['table_address']+i,value,1)
    for addr,width,value in case.get('mutations',[]):mem.put(addr,value,width)
    return regs,mem

def compare(case,g,source,candidate):
    delta=HOST_ORIGIN-gen.START;regs,mem=setup(case,g)
    cls=TemporalMutationMachine if case.get('temporal_mutation') else whole.WholeMachine
    left=cls(prior.abstract_code(source),regs,copy.deepcopy(mem),case,gen.CORE+delta,tail=gen.TAIL+delta)
    right=cls(prior.abstract_code(candidate),regs,copy.deepcopy(mem),case,g['asm'].start+delta,
        g['labels']['sfc']+delta,g['labels']['fallback']+delta,g['labels']['tail']+delta)
    left.pc=right.pc=HOST_ORIGIN;left.run();right.run()
    gen.require(left.calls==right.calls,'Helper arguments/order differ: '+case['name'])
    gen.require(left.mem.writes==right.mem.writes and left.mem.bytes==right.mem.bytes,'Original stores differ: '+case['name'])
    gen.require(all(left.prefix_state[i]==right.prefix_state[i] for i in range(31) if i!=22),'Builder GPR differs beyond declared s6: '+case['name'])
    gen.require(left.prefix_state[22]==(right.prefix_state[22]&3),'Native s6 movement bits differ')
    gen.require(all(left.r[i]==regs[i] and right.r[i]==regs[i] for i in whole.CALLEE_SAVED),'Callee/frame/return not restored')
    expected_path='sfc' if case['sfc'] else 'fallback'
    gen.require(right.events==[expected_path],'Wrong path: '+case['name']+str(right.events))
    if case['sfc']:
        gl,el=case.get('levels',(2,4));c=case['core'];want=prior.expected(g,case['side'],gl,el,c['attack_morale'],c['defense_morale'])
        gen.require(right.tail_core==want,'Core arithmetic mismatch')
        gen.require(right.r[2]==min(65000,max(10,want)),'Preserved PS1 tail clamp mismatch')
    else:
        gen.require(right.r[2]==left.r[2],'Fallback returned different native result')
    return dict(name=case['name'],caller=hex(case['caller']),side=case['side'],path=right.events[0],
        original_return=left.r[2],candidate_core=right.tail_core,candidate_return=right.r[2],
        helper_calls=len(right.calls),original_stores=len(right.mem.writes),
        post_builder_gm_level=right.mem.bytes[0x8019a726])

def cases():
    result=[]
    def add(name,side=0,caller=0x80095284,sfc=False,**kw):
        result.append(dict(name=name,side=side,caller=caller,sfc=sfc,core=whole.core_fixture(side),**kw))
    for side in [0,1]:
        for gl in range(1,5):
            for el in range(1,5):
                for ma,md in [(100,100),(0,0),(0,200),(200,0),(200,200),(50,150),(137,119)]:
                    add(f'finite_{side}_{gl}_{el}_{ma}_{md}',side,sfc=True,levels=(gl,el))
                    result[-1]['core']['attack_morale']=ma;result[-1]['core']['defense_morale']=md
    for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x87654320]:
        for side in [0,1]:add(f'other_caller_{caller:x}_{side}',side,caller)
    for level in [0,5,99,255]:
        add('gm_level_'+str(level),levels=(level,4));add('enemy_level_'+str(level),levels=(2,level))
    for direction in [(8,7,1),(62,9,1),(62,7,3),(7,62,1),(62,62,1)]:add('direction_'+str(direction),direction=direction)
    for side in [0,1]:
        for flags in [0,1,4,6,7,0xffff]:add(f'flags_{flags}_{side}',side,flags=flags)
        add('wrong_result_'+str(side),side,result=0x80100000)
    for name,u,r,p,rid,pid in [('enemy',0x8019a5f8,0x8019aebc,0x8019a7c0,224,322),('gm',0x8019a288,0x8019ad36,0x8019a724,211,170)]:
        for label,addr,width,value in [('unit',u,4,0),('status',u+8,4,0x1ffff),('robot_id',r,2,rid+1),('variant',r+2,2,0x200),('pilot_row',r+16,1,1),('pilot_id',p,2,pid+1)]+[(f'upgrade_parts_{off}',r+off,1,1) for off in [4,6,18,19,20,21]]:
            add(name+'_'+label,mutations=[(addr,width,value)])
        for morale in [201,255]:add(name+'_morale_'+str(morale),mutations=[(p+9,1,morale)])
    add('mode_not_space',map_byte=8);add('linked',mutations=[(whole.INNER_SP+0x5d0,1,0)])
    # Exercise current resources and legal weapon-stage fields without SFC ownership.
    for name,addr,width,value in [('enemy_hp',0x8019aebc+22,2,1),('gm_en',0x8019ad36+24,2,1),('gm_ammo',0x8019bb49,1,0),('enemy_weapon_stage',0x8019aebc+7,1,0xaa),('gm_weapon_stage',0x8019ad36+8,1,0xaa)]:
        add('unowned_'+name,sfc=True,mutations=[(addr,width,value)])
    rng=random.Random(0x71)
    for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x80095284]:
        for i in range(100):
            add(f'fallback_scalar_{caller:x}_{i}',i&1,caller,levels=(5,4))
            result[-1]['core']=dict(weapon_power=rng.randrange(65536),weapon_percent=rng.choice([0,40,70,100]),pilot_attack=rng.randrange(256),attack_morale=rng.randrange(256),attack_percent=rng.randrange(256),armor=rng.randrange(65536),defense_morale=rng.randrange(256),defense_percent=rng.randrange(256),tile_percent=rng.randrange(256),selector=i&1)
    add('temporal_raw_level_negative',sfc=True,temporal_mutation=True)
    for i,c in enumerate(result):c['seed']=0x710000+i
    return result

def validate():
    g=gen.generate();source=whole.original_words()
    candidate={gen.START+4*i:w for i,w in enumerate(struct.unpack('<%dI'%(g['code_bytes']//4),g['payload'][:g['code_bytes']]))}
    static=prior.static_audit(g)
    rows=[compare(case,g,source,candidate) for case in cases()]
    negative=next(r for r in rows if r['name']=='temporal_raw_level_negative')
    gen.require(negative['path']=='sfc' and negative['candidate_core']==325 and negative['post_builder_gm_level']==5,'Temporal negative control not demonstrated')
    temporal=dict(case=negative,raw_stability_assumption_valid=False,native_fallback_claim=False,
        hypothetical_post_builder_observer_accepts=False,meaning='Callee-save preservation alone does not prove raw-field stability; stop/discard required before SFC acceptance.')
    regular=[r for r in rows if r['name']!='temporal_raw_level_negative']
    return dict(layout=gen.summary(),static=static,tests=dict(total_cases=len(rows),ordinary_cases=len(regular),sfc_cases=sum(r['path']=='sfc' for r in regular),fallback_cases=sum(r['path']=='fallback' for r in regular),five_caller_scalar_cases=500),
        helper_order_arguments_equal=True,all_original_stores_equal=True,callee_saved_stack_return_restored=True,
        internal_s6_difference_intentional=True,source_bundle=g['source_bundle'],temporal_negative_control=temporal,
        native_execution=False,media_created=False,original_helper_bodies_executed=False,rows=rows)

if __name__=='__main__':print(json.dumps(validate(),indent=2))
