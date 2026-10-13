# SPDX-License-Identifier: MIT
"""Explicit multi-span CFG and bounded host interpretation; no native execution."""
import copy,json,struct
import bootstrap
import contract_audit
import generate_candidate as gen
prior=gen.load_module(gen.INTEGRATION/'live-stat-adapter/host_validation.py','split_prior_host')
distributed=gen.load_module(gen.INTEGRATION/'distributed-live-stat-adapter/host_validation.py','split_previous_negative_fixture')
whole=prior.whole

class MachineJ:
    """Selfcode-only model with MIPS-I load/branch delay and opcode2 J."""
    def __init__(self,rows,labels,regs,mem,start):
        self.code={r['pc']:r['word'] for r in rows};self.labels=labels;self.r=list(regs);self.mem=mem
        self.pc=start;self.branch=None;self.load=None;self.lo=0;self.hi=0;self.trace=[]
    def run(self):
        for unused in range(2500):
            if self.pc in [self.labels['fallback'],self.labels['tail']]:return self.pc
            gen.require(self.pc in self.code,'Self model reached non-code or data')
            w=self.code[self.pc];op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;sa=w>>6&31;fn=w&63;im=w&65535;s=im-65536 if im&32768 else im
            old=list(self.r);oldbranch=self.branch;oldload=self.load;self.branch=None;self.load=None;written=set();pc=self.pc
            def put(r,v):
                if r:self.r[r]=v&0xffffffff;written.add(r)
            if w==0:pass
            elif op in (35,36,37):self.load=(rt,self.mem.read((old[rs]+s)&0xffffffff,{35:4,36:1,37:2}[op]))
            elif op==15:put(rt,im<<16)
            elif op==9:put(rt,old[rs]+s)
            elif op==12:put(rt,old[rs]&im)
            elif op==13:put(rt,old[rs]|im)
            elif op==14:put(rt,old[rs]^im)
            elif op==2:self.branch=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
            elif op in (4,5):self.branch=pc+4+4*s if (old[rs]==old[rt])==(op==4) else pc+8
            elif op==0:
                if fn==0:put(rd,old[rt]<<sa)
                elif fn==2:put(rd,old[rt]>>sa)
                elif fn==33:put(rd,old[rs]+old[rt])
                elif fn==35:put(rd,old[rs]-old[rt])
                elif fn==37:put(rd,old[rs]|old[rt])
                elif fn==38:put(rd,old[rs]^old[rt])
                elif fn==43:put(rd,int(old[rs]<old[rt]))
                elif fn==25:
                    val=old[rs]*old[rt];self.lo=val&0xffffffff;self.hi=val>>32
                elif fn==27:
                    gen.require(old[rt]!=0,'Zero divisor');self.lo=old[rs]//old[rt];self.hi=old[rs]%old[rt]
                elif fn==18:put(rd,self.lo)
                else:raise ValueError('Unapproved self instruction')
            else:raise ValueError('Unapproved self opcode')
            if oldload is not None and oldload[0] not in written and oldload[0]:self.r[oldload[0]]=oldload[1]
            self.r[0]=0;self.trace.append(pc);self.pc=oldbranch if oldbranch is not None else pc+4
        raise ValueError('Self model bound exceeded')


def run(side=0,gm_level=2,enemy_level=4,ma=100,md=100,mutate=None,g=None):
    g=gen.generate() if g is None else g
    r,mem=prior.fixture(side,gm_level,enemy_level,ma,md);prior.put_table(mem,g)
    if mutate:mutate(r,mem)
    mem.reads=[];before=copy.deepcopy(mem.overrides)
    rows=g['bridge_asm'].rows+g['guard_asm'].rows+g['core_asm'].rows
    m=MachineJ(rows,g['labels'],r,mem,g['labels']['bridge']);end=m.run()
    gen.require(mem.overrides==before,'Added memory store')
    keep=list(range(16,24))+[28,29,30,31]
    if end==g['labels']['tail']:keep.remove(17);keep.remove(18)
    gen.require(all(m.r[i]==r[i] for i in keep),'Added code clobbered preserved register')
    gen.require(m.r[31]==r[31] and m.r[29]==r[29],'Cross-span J changed RA or SP')
    return g,r,m,end


def cfg(decoded,start):
    pending=[(start,None)];graph={}
    while pending:
        node=pending.pop()
        if node in graph:continue
        pc,owner=node;gen.require(pc in decoded,'CFG reached gap/data/padding '+hex(pc));row=decoded[pc]
        if owner is not None:
            prior_row=decoded[owner];gen.require(not row['direct'] and not row['indirect'],'Transfer in delay slot')
            if prior_row['name']=='jal':targets=[owner+8]
            elif prior_row['name']=='j':targets=[prior_row['direct'][1]]
            elif prior_row['indirect']:targets=[]
            elif prior_row['name']=='beq' and not prior_row['read']:targets=[prior_row['direct'][1]]
            else:targets=[prior_row['direct'][1],owner+8]
            successors=[(t,None) for t in dict.fromkeys(targets)]
        elif row['direct'] or row['indirect']:successors=[(pc+4,pc)]
        else:successors=[(pc+4,None)]
        graph[node]=successors;pending.extend(n for n in successors if n not in graph)
    return graph


def static_audit(g):
    audit=gen.load_module(gen.OLD/'entry-audit/audit.py','split_entry_audit')
    decoded={pc:audit.decode(w,pc) for pc,w in g['code'].items()};graph=cfg(decoded,gen.START)
    hazards=[]
    for node,succ in graph.items():
        row=decoded[node[0]]
        if row['load']:
            for nxt in succ:
                if row['write']&decoded[nxt[0]]['read']:hazards.append(('load',hex(node[0]),hex(nxt[0])))
        if row['name'] in ('mflo','mfhi'):
            def examine(n,depth):
                if decoded[n[0]]['write']&{'HI','LO'}:hazards.append(('hilo',hex(node[0]),hex(n[0])))
                if depth>1:
                    for nxt in graph[n]:examine(nxt,depth-1)
            for nxt in succ:examine(nxt,2)
    gen.require(not hazards,'Delay hazard: '+str(hazards))
    d,load=gen.original();source={pc:audit.decode(struct.unpack_from('<I',d,pc-load+2048)[0],pc) for pc in range(gen.START,gen.END,4)}
    calls=lambda rows:[r['direct'][1] for pc,r in sorted(rows.items()) if r['name']=='jal']
    stores=lambda rows:[r['memory'] for pc,r in sorted(rows.items()) if r['memory'] and r['memory']['kind']=='write']
    gen.require(calls(source)==calls(decoded),'Helper target list changed')
    gen.require(stores(source)==stores(decoded),'Original store sequence changed')
    core_live=audit.live_in(source,audit.cfg(source,gen.CORE,gen.TAIL))[(gen.CORE,None)]
    tail_live=audit.live_in(source,audit.cfg(source,gen.TAIL,gen.END))[(gen.TAIL,None)]
    temporaries=set('v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 t8 t9'.split())
    gen.require(not temporaries&(core_live|tail_live),'Guard temporary live at original fallback/tail boundary')
    protected=set('s0 s1 s2 s3 s4 s5 s6 s7 gp sp fp ra'.split())
    gen.require(all(not decoded[row['pc']]['write']&protected for row in g['guard_asm'].rows),'External guard clobbers preserved state')
    function=g['spans'][0];off=g['labels']['fallback']-gen.START
    gen.require(function['payload'][off:off+312]==d[gen.CORE-load+2048:gen.TAIL-load+2048],'Fallback bytes differ')
    transfers=[]
    for label,target in [('bridge',gen.EXTERNAL_START),('accept_thunk',g['labels']['sfc']),('reject_thunk',g['labels']['fallback'])]:
        pc=g['labels'][label];row=decoded[pc]
        gen.require(g['code'][pc]>>26==2 and row['direct']==('j',target),'Far transfer is not a true J')
        gen.require(g['code'][pc+4]==0 and not row['write'],'Far transfer writes a register or non-NOP delay')
        transfers.append(dict(name=label,pc=hex(pc),target=hex(target),opcode=2,register_writes=[]))
    for row in g['guard_asm'].rows:
        if row['word']>>26 in (4,5):
            im=row['word']&65535;im=im-65536 if im&32768 else im;target=row['pc']+4+im*4
            gen.require(gen.EXTERNAL_START<=target<gen.TABLE_ADDRESS,'Guard conditional branch is not local')
    gen.require(gen.END not in g['code'],'Original next helper entry was overwritten')
    gen.require(any(r['direct']==('jal',gen.END) for r in decoded.values()),'Original END helper target was relocated')
    return dict(code_instructions=len(decoded),cfg_nodes=len(graph),load_branch_hilo_delays='pass',no_data_padding_or_gap_reachable=True,
        original_helper_target_order_equal=True,original_store_abi_equal=True,fallback_312_bytes_identical=True,
        external_conditional_branches_local=True,cross_span_transfers=transfers,new_link_register_writes=0,
        original_end_helper_target_preserved=True,temporary_boundary_liveness='pass',
        old_core_live_in=sorted(core_live),old_tail_live_in=sorted(tail_live),external_guard_preserves_all_callee_sp_ra=True)


def whole_comparison(g):
    source=whole.original_words();rows=[]
    case_list=distributed.cases()
    for case in case_list:
        if case.get('temporal_mutation'):case['sfc']=False
        r,mem=distributed.setup(case,g)
        cls=distributed.TemporalMutationMachine if case.get('temporal_mutation') else whole.WholeMachine
        left=cls(source,r,copy.deepcopy(mem),case,gen.CORE,tail=gen.TAIL)
        right=cls(g['code'],r,copy.deepcopy(mem),case,g['labels']['bridge'],g['labels']['sfc'],g['labels']['fallback'],g['labels']['tail'])
        left.run();right.run()
        gen.require(left.calls==right.calls,'Helper arguments/order differ '+case['name'])
        gen.require(left.mem.writes==right.mem.writes and left.mem.bytes==right.mem.bytes,'Original stores differ '+case['name'])
        gen.require(left.prefix_reads==right.prefix_reads,'Builder reads differ')
        gen.require(all(left.prefix_state[i]==right.prefix_state[i] for i in range(31)),'Builder GPR differs')
        gen.require(all(left.r[i]==r[i] and right.r[i]==r[i] for i in whole.CALLEE_SAVED),'RA/SP/callee-save not restored')
        gen.require(right.events==['sfc' if case['sfc'] else 'fallback'],'Wrong arithmetic path '+case['name'])
        if case['sfc']:
            gl,el=case.get('levels',(2,4));c=case['core'];want=prior.expected(g,case['side'],gl,el,c['attack_morale'],c['defense_morale'])
            gen.require(right.tail_core==want and right.r[2]==min(65000,max(10,want)),'SFC core/tail differs')
        else:gen.require(left.r[2]==right.r[2],'Fallback result differs')
        rows.append(dict(name=case['name'],caller=hex(case['caller']),side=case['side'],path=right.events[0],original_return=left.r[2],candidate_return=right.r[2],candidate_core=right.tail_core,
            post_builder_gm_level=right.mem.bytes[0x8019a726],helper_calls=len(right.calls),store_count=len(right.mem.writes),restored_ra=hex(right.r[31]),restored_sp=hex(right.r[29])))
    temporal=next(r for r in rows if r['name']=='temporal_raw_level_negative')
    gen.require(temporal['path']=='fallback' and temporal['post_builder_gm_level']==5 and temporal['candidate_return']==temporal['original_return'],'Post-builder change did not reject')
    return dict(cases=len(rows),sfc_cases=sum(r['path']=='sfc' for r in rows),fallback_cases=sum(r['path']=='fallback' for r in rows),five_caller_scalar_cases=500,
        helper_order_arguments_equal=True,original_builder_reads_registers_equal=True,all_stores_equal=True,ra_sp_callee_saved_restored=True,
        temporal_raw_level_change_rejected=temporal,rows=rows)


def validate():
    g=gen.generate();previous=prior.run
    try:
        prior.run=run;finite=prior.arithmetic_and_rejections(g)
    finally:prior.run=previous
    return dict(layout=gen.summary(),static=static_audit(g),finite=finite,whole=whole_comparison(g),source_bundle=g['source_bundle'],
        relocation_comparison=contract_audit.relocation_comparison(g),
        startup=contract_audit.startup_contract(),bootstrap=bootstrap.summary(g['spans'][1]['payload']),
        native_execution=False,media_created=False,owner_safety_proved=False,loader_lba_proved=False)

def public_summary(result):
    """Publish aggregate evidence without per-case rows or a full derived table."""
    value=copy.deepcopy(result)
    value['finite'].pop('all_finite_rows')
    value['whole'].pop('rows')
    source=value.pop('source_bundle')
    value['source_scope']=dict(source_sha256=source['source_sha256'],actor_count=2,
        weapon_count=2,levels=[1,2,3,4],terrain='space',derived_stat_rows=8,
        source_payload_or_full_table_dump_included=False)
    return value

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aggregate',action='store_true',help='Omit private per-case rows and full derived table')
    args=parser.parse_args();result=validate()
    print(json.dumps(public_summary(result) if args.aggregate else result,indent=2))
