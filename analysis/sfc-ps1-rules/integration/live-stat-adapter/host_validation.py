# SPDX-License-Identifier: MIT
"""Host-only arithmetic, rejection, ABI, and abstract whole-function comparison."""
import copy, json, random, struct, sys
from pathlib import Path
import generate_candidate as gen

# Prior pure host model is reused, with this module's generator bound normally.
legacy = gen.load_module(gen.OLD/'host_model.py', 'live_stat_legacy_host')
sys.path.insert(0,str(gen.OLD/'compaction'))
whole = gen.load_module(gen.OLD/'compaction/whole_function_test.py','live_stat_whole_host')
Memory, Machine = legacy.Memory, legacy.Machine


def fixture(side=0, gm_level=2, enemy_level=4, ma=100, md=100):
    regs, mem = legacy.fixture(side)
    mem.put(0x8019a724+2,gm_level,1); mem.put(0x8019a7c0+2,enemy_level,1)
    mem.put(0x8019a724+9,ma if side else md,1)
    mem.put(0x8019a7c0+9,md if side else ma,1)
    mem.put(regs[29]+0x379,ma,1); mem.put(regs[29]+0x3a9,md,1)
    return regs, mem


def put_table(mem,g):
    for i,value in enumerate(g['table_bytes']):mem.put(g['table_address']+i,value,1)


def expected(g,side,gl,el,ma,md):
    gm,enemy=g['source_bundle']['actors']
    rows=[gm['rows'][gl-1],enemy['rows'][el-1]]
    at,de=(rows[1],rows[0]) if side==0 else (rows[0],rows[1])
    return max(0,(10*at['attack_byte']+at['weapon_base_power'])*at['joint_percent']*ma-
               de['defense_value']*de['joint_percent']*md)//10000


def run(side=0,gm_level=2,enemy_level=4,ma=100,md=100,mutate=None,g=None):
    g=gen.generate() if g is None else g
    regs,mem=fixture(side,gm_level,enemy_level,ma,md);put_table(mem,g)
    if mutate:mutate(regs,mem)
    mem.reads=[];before=copy.deepcopy(mem.overrides)
    machine=Machine(g['asm'].rows,g['labels'],regs,mem)
    end=machine.run()
    gen.require(mem.overrides==before,'Adapter wrote memory')
    keep=list(range(16,24))+[28,29,30,31]
    if end==g['labels']['tail']:keep.remove(17);keep.remove(18)
    gen.require(all(machine.r[i]==regs[i] for i in keep),'Adapter clobbered preserved input')
    return g,regs,machine,end


def negative_cases():
    result=[]
    def field(name,addr,width,value):result.append((name,lambda r,m,addr=addr,width=width,value=value:m.put(addr,value,width)))
    def stack(name,off,width,value):result.append((name,lambda r,m,off=off,width=width,value=value:m.put(r[29]+off,value,width)))
    for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x87654320]:stack('caller_'+hex(caller),0x404,4,caller)
    for pointer in [0,0xdeadbeef,0x8013c108]:stack('result_'+hex(pointer),0x3ec,4,pointer)
    for value in [0,1,4,6,7,0xffff]:field('flags_'+str(value),0x8013c110,2,value)
    stack('half',0x3d8,1,128);stack('linked',0x5d0,1,0)
    result.append(('weapon_id',lambda r,m:m.put(r[19]+44,784,2)))
    for name,reg,value in [('attacker','fp',8),('defender','s5',9),('weapon_slot','s4',7),('tile','s1',25),('factor','s7',99)]:
        result.append((name,lambda r,m,reg=reg,value=value:r.__setitem__(gen.R[reg],value)))
    for name,unit,robot,pilot,rid,pid in [('enemy',0x8019a5f8,0x8019aebc,0x8019a7c0,224,322),('gm',0x8019a288,0x8019ad36,0x8019a724,211,170)]:
        field(name+'_unit',unit,4,0);field(name+'_status',unit+8,4,0x1ffff)
        field(name+'_robot',robot,2,rid+1);field(name+'_variant_hp',robot+2,2,0x200)
        for off in [4,6,18,19,20,21]:field(name+'_upgrade_part_'+str(off),robot+off,1,1)
        field(name+'_pilot_row',robot+16,1,1);field(name+'_pilot',pilot,2,pid+1)
        for level in [0,5,99,255]:field(name+'_level_'+str(level),pilot+2,1,level)
        for morale in [201,255]:field(name+'_morale_'+str(morale),pilot+9,1,morale)
    field('terrain_mode',0x80150391,1,8)
    stack('prepared_attack_mismatch',0x379,1,99);stack('prepared_defense_mismatch',0x3a9,1,99)
    return result


def arithmetic_and_rejections(g):
    rows=[]
    for side in [0,1]:
        for gl in range(1,5):
            for el in range(1,5):
                for ma,md in [(100,100),(0,0),(0,200),(200,0),(200,200),(50,150),(137,119)]:
                    _,r,m,end=run(side,gl,el,ma,md,g=g)
                    want=expected(g,side,gl,el,ma,md)
                    gen.require(end==g['labels']['tail'] and m.r[17]==want,'Finite arithmetic mismatch')
                    gen.require(m.r[18]==0x51eb851f,'Tail divisor ABI mismatch')
                    rows.append(dict(side=side,gm_level=gl,enemy_level=el,ma=ma,md=md,core=want))
    rejected=[]
    for name,mutate in negative_cases():
        _,r,m,end=run(mutate=mutate,g=g)
        gen.require(end==g['labels']['fallback'],'Unsupported condition accepted: '+name)
        rejected.append(name)
    # No caller-owned read follows an unknown saved caller.
    for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x87654320]:
        _,r,m,end=run(mutate=lambda r,m:m.put(r[29]+0x404,caller,4),g=g)
        gen.require(m.mem.reads==[(r[29]+0x404,4)],'Unknown caller read an actual-only frame field')
    # Current resources and native weapon-stage bytes have no adapter ownership.
    for addr,width,value in [(0x8019aebc+22,2,1),(0x8019ad36+22,2,1),(0x8019aebc+24,2,1),(0x8019ad36+24,2,1),(0x8019bb49,1,0),(0x8019aebc+7,1,0xaa),(0x8019ad36+8,1,0xaa)]:
        _,r,m,end=run(mutate=lambda r,m:m.put(addr,value,width),g=g)
        gen.require(end==g['labels']['tail'] and m.r[17]==325,'Unowned resource/weapon-stage affected adapter')
    return dict(arithmetic_cases=len(rows),negative_cases=len(rejected),negative_case_names=rejected,
                representative=[next(x for x in rows if x['side']==s and x['gm_level']==2 and x['enemy_level']==4 and x['ma']==100 and x['md']==100) for s in [0,1]],
                all_finite_rows=rows)


def fallback_comparison(g):
    rng=random.Random(0x69)
    count=0
    for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x80095284]:
        for i in range(100):
            c=dict(weapon_power=rng.randrange(65536),weapon_percent=rng.choice([0,40,70,100]),pilot_attack=rng.randrange(256),attack_morale=rng.randrange(256),attack_percent=rng.randrange(256),armor=rng.randrange(65536),defense_morale=rng.randrange(256),defense_percent=rng.randrange(256),tile_percent=rng.randrange(256),selector=i&1)
            r,mem=fixture(i&1);put_table(mem,g);legacy.set_core_input(r,mem,c);mem.put(r[29]+0x404,caller,4)
            if caller==0x80095284:mem.put(0x8019a724+2,5,1) # explicitly unsupported actual level
            orig=Machine(legacy.core_rows(gen.CORE),{'fallback':0xffffffff,'tail':gen.TAIL},r,copy.deepcopy(mem),gen.CORE);orig.run()
            new=Machine(g['asm'].rows+legacy.core_rows(g['labels']['fallback']),{'fallback':0xffffffff,'tail':g['labels']['tail']},r,copy.deepcopy(mem),g['asm'].start);new.run()
            gen.require(all(orig.r[j]==new.r[j] for j in list(range(16,24))+[28,29,30,31]),'Fallback live state differs')
            gen.require(orig.mem.overrides==new.mem.overrides,'Fallback memory differs')
            count+=1
    return dict(cases=count,known_callers=5,all_original_core_and_live_registers_equal=True)


def static_audit(g):
    audit=gen.load_module(gen.OLD/'entry-audit/audit.py','live_stat_entry_audit')
    words=struct.unpack('<%dI'%(g['code_bytes']//4),g['payload'][:g['code_bytes']])
    decoded={gen.START+i*4:audit.decode(w,gen.START+i*4) for i,w in enumerate(words)}
    graph=audit.cfg(decoded,gen.START,gen.START+g['code_bytes'])
    for node in graph:
        if node[1] is not None:
            owner=decoded[node[1]]
            if owner['name']=='beq' and not owner['read']:graph[node]=[(owner['direct'][1],None)]
    hazards=[]
    for node,succ in graph.items():
        row=decoded[node[0]]
        if row['load']:
            for nxt in succ:
                if nxt in graph and row['write']&decoded[nxt[0]]['read']:hazards.append(('load',hex(node[0]),hex(nxt[0])))
        if row['name'] in ('mflo','mfhi'):
            def examine(n,depth):
                if n not in graph:return
                if decoded[n[0]]['write']&{'HI','LO'}:hazards.append(('hilo',hex(node[0]),hex(n[0])))
                if depth>1:
                    for nxt in graph[n]:examine(nxt,depth-1)
            for nxt in succ:examine(nxt,2)
    gen.require(not hazards,'Static delay hazard: '+str(hazards))
    d,load=gen.original();old={pc:audit.decode(struct.unpack_from('<I',d,pc-load+2048)[0],pc) for pc in range(gen.START,gen.END,4)}
    old_calls=[x['direct'][1] for x in old.values() if x['name']=='jal'];calls=[x['direct'][1] for x in decoded.values() if x['name']=='jal']
    gen.require(old_calls==calls,'Helper target ordering changed')
    stores=lambda rows:[x['memory'] for x in rows.values() if x['memory'] and x['memory']['kind']=='write']
    gen.require(stores(old)==stores(decoded),'Store ABI changed')
    coreoff=g['labels']['fallback']-gen.START
    gen.require(g['payload'][coreoff:coreoff+312]==d[gen.CORE-load+2048:gen.TAIL-load+2048],'Fallback bytes differ')
    gen.require(all(not x['memory'] or x['memory']['kind']!='write' for pc,x in decoded.items() if g['asm'].start<=pc<g['asm'].pc),'Added store')
    core_live=audit.live_in(old,audit.cfg(old,gen.CORE,gen.TAIL))[(gen.CORE,None)]
    tail_live=audit.live_in(old,audit.cfg(old,gen.TAIL,gen.END))[(gen.TAIL,None)]
    temps=set('v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 t8 t9'.split())
    gen.require(not temps&(core_live|tail_live),'Temporary live at preserved boundary')
    return dict(code_instructions=len(words),data_not_decoded_as_code=True,load_branch_hilo_delays='pass',helper_target_order_unchanged=True,
        original_store_abi_sequence_unchanged=True,fallback_bytes_identical=True,temporary_liveness='pass',new_stores=0)

# Abstract instruction-map coordinates keep an oversized layout from aliasing a
# retained external helper PC. This is host bookkeeping, not a RAM/carrier plan;
# neither code nor data are installed into the PS1 or emitted to a file.
HOST_ORIGIN=0x81000000

def abstract_code(code):
    delta=HOST_ORIGIN-gen.START;out={}
    for pc,w in code.items():
        if w>>26==2:
            target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
            gen.require(target in code,'Unexpected external jump')
            w=(w&0xfc000000)|(((target+delta)>>2)&0x3ffffff)
        out[pc+delta]=w
    return out


def whole_comparison(g):
    delta=HOST_ORIGIN-gen.START
    original=whole.original_words()
    candidate={gen.START+i*4:w for i,w in enumerate(struct.unpack('<%dI'%(g['code_bytes']//4),g['payload'][:g['code_bytes']]))}
    rows=[]
    cases=[]
    for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x80095284]:
        for side in [0,1]:
            levels=[(2,4)] if caller!=0x80095284 else [(gl,el) for gl in range(1,5) for el in range(1,5)]+[(0,4),(2,5)]
            for gl,el in levels:cases.append((caller,side,gl,el,None))
    for name,mutate in negative_cases():
        if name.startswith(('caller_','result_','flags_','attacker','defender','weapon_slot','tile','factor','half','linked','prepared_','weapon_id')):continue
        cases.append((0x80095284,0,2,4,(name,mutate)))
    raw=gen.private_file('resource-natural-battle/battle24-start-one-battle/initial.ram').read_bytes()
    gen.require(gen.sha(raw)==gen.RAM_SHA,'RAM pin mismatch')
    for number,(caller,side,gl,el,negative) in enumerate(cases):
        case=dict(seed=0x690000+number,caller=caller,side=side,core=whole.core_fixture(side))
        regs,mem=whole.fixture(case)
        # Opaque helper results remain synthetic. Raw profile bytes are from the
        # pinned saved input, then level/morale are explicit test inputs.
        for addr,n in [(0x8013bd28,20),(0x8019a218,2048),(0x8019a6b8,0x390),(0x8019ac28,0x780)]:
            for i,value in enumerate(raw[addr-0x80000000:addr-0x80000000+n]):mem.put(addr+i,value,1)
        mem.put(0x8019a724+2,gl,1);mem.put(0x8019a7c0+2,el,1)
        mem.put(0x8019a724+9,100,1);mem.put(0x8019a7c0+9,100,1)
        # Both saved coordinates must have the same semantic tile24.
        mem.put(whole.MAP_BASE+20*64+3,24,1)
        for i,value in enumerate(g['table_bytes']):mem.put(g['table_address']+i,value,1)
        if negative:
            # Only raw-address mutation cases reach this block.
            class PutView:
                def put(self,addr,value,width):mem.put(addr,value,width)
            negative[1](regs,PutView())
        left=whole.WholeMachine(abstract_code(original),regs,copy.deepcopy(mem),case,gen.CORE+delta,tail=gen.TAIL+delta)
        right=whole.WholeMachine(abstract_code(candidate),regs,copy.deepcopy(mem),case,g['asm'].start+delta,
             g['labels']['sfc']+delta,g['labels']['fallback']+delta,g['labels']['tail']+delta)
        left.pc=right.pc=HOST_ORIGIN
        left.run();right.run()
        gen.require(left.calls==right.calls,'Whole helper arguments/order differ')
        gen.require(left.mem.writes==right.mem.writes and left.mem.bytes==right.mem.bytes,'Whole memory effects differ')
        gen.require(left.prefix_reads==right.prefix_reads,'Whole builder reads differ')
        gen.require(all(left.prefix_state[j]==right.prefix_state[j] for j in range(31)),'Whole builder registers differ')
        gen.require(all(left.r[j]==regs[j] and right.r[j]==regs[j] for j in whole.CALLEE_SAVED),'Whole saved state restoration differs')
        supported=caller==0x80095284 and 1<=gl<=4 and 1<=el<=4 and negative is None
        want=expected(g,side,gl,el,100,100) if supported else left.r[2]
        gen.require(right.r[2]==want and right.events==['sfc' if supported else 'fallback'],'Whole result/path differs: '+str((caller,side,gl,el,negative,right.events,right.r[2],want)))
        rows.append(dict(caller=hex(caller),side=side,gm_level=gl,enemy_level=el,negative=negative[0] if negative else None,path=right.events[0],original=left.r[2],candidate=right.r[2]))
    return dict(cases=len(rows),sfc_cases=sum(r['path']=='sfc' for r in rows),fallback_cases=sum(r['path']=='fallback' for r in rows),
        helper_order_arguments_equal=True,all_writes_equal=True,callee_stack_return_restored=True,host_abstract_coordinates_only=True,rows=rows)


def validate():
    g=gen.generate()
    return dict(layout=gen.summary(),static=static_audit(g),finite=arithmetic_and_rejections(g),fallback=fallback_comparison(g),whole=whole_comparison(g),
        source_bundle=g['source_bundle'],native_execution=False,media_created=False,helper_bodies_executed=False)

if __name__=='__main__':print(json.dumps(validate(),indent=2))
