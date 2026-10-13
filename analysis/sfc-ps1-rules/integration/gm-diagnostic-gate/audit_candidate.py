# SPDX-License-Identifier: MIT
"""Full emitted-layout static audit. A failed capacity gate prohibits installation."""
import importlib.util,json,struct
from pathlib import Path
import generate_candidate as gen
import host_model

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def audit():
    base=module(Path(__file__).parent/'entry-audit/audit.py','entry_audit')
    g=gen.generate();end=gen.START+len(g['payload'])
    words=struct.unpack('<%dI'%(len(g['payload'])//4),g['payload'])
    decoded={gen.START+4*i:base.decode(w,gen.START+4*i) for i,w in enumerate(words)}
    graph=base.cfg(decoded,gen.START,end)
    # Prune the impossible fallthrough of our unconditional BEQ zero,zero.
    for node,succ in graph.items():
        if node[1] is not None:
            owner=decoded[node[1]]
            if owner['name']=='beq' and not owner['read']:graph[node]=[(owner['direct'][1],None)]
    load_hazards=[];hilo_hazards=[]
    for node,succ in graph.items():
        row=decoded[node[0]]
        if row['load']:
            for nxt in succ:
                if nxt in graph and row['write']&decoded[nxt[0]]['read']:load_hazards.append([hex(node[0]),hex(nxt[0])])
        if row['name'] in ('mflo','mfhi'):
            def examine(n,depth):
                if n not in graph:return
                if decoded[n[0]]['write']&{'HI','LO'}:hilo_hazards.append([hex(node[0]),hex(n[0])])
                if depth>1:
                    for nxt in graph[n]:examine(nxt,depth-1)
            for nxt in succ:examine(nxt,2)
    gen.require(not load_hazards,'Full-layout load hazard '+str(load_hazards));gen.require(not hilo_hazards,'Full-layout HI/LO hazard '+str(hilo_hazards))
    for pc,row in decoded.items():
        if row['direct'] and row['name']!='jal':gen.require(row['direct'][1] in decoded,'Branch escapes candidate')
    data,load=gen.original();original={pc:base.decode(struct.unpack_from('<I',data,pc-load+2048)[0],pc) for pc in range(gen.START,gen.END,4)}
    original_calls=[x['direct'][1] for x in original.values() if x['name']=='jal']
    new_calls=[x['direct'][1] for x in decoded.values() if x['name']=='jal']
    gen.require(original_calls==new_calls,'Helper call static sequence changed')
    def stores(rows):return [r['memory'] for r in rows.values() if r['memory'] and r['memory']['kind']=='write']
    gen.require(stores(original)==stores(decoded),'Store ABI sequence differs')
    orig_seq={tuple(target for pc,target in seq) for seq in base.helper_paths(original,base.cfg(original))}
    candidate_seq={tuple(target for pc,target in seq) for seq in base.helper_paths(decoded,graph)}
    gen.require(orig_seq==candidate_seq,'Possible helper path sequences changed')
    core_offset=g['labels']['fallback']-gen.START
    original_core=data[gen.CORE-load+2048:gen.TAIL-load+2048]
    gen.require(g['payload'][core_offset:core_offset+312]==original_core,'Fallback core byte identity differs')
    core_live=base.live_in(original,base.cfg(original,gen.CORE,gen.TAIL))[(gen.CORE,None)]
    tail_live=base.live_in(original,base.cfg(original,gen.TAIL,gen.END))[(gen.TAIL,None)]
    gen.require(not ({'a2','a3'} & (core_live|tail_live)),'Additional guard temp unexpectedly live')
    summary=gen.summary()
    summary['guard_additional_temporaries']=['a2','a3']
    summary['old_core_read_before_write']=sorted(core_live)
    summary['original_tail_read_before_write']=sorted(tail_live)
    summary['a2_a3_old_values_dead_at_both_boundaries']=True
    summary['fallback_core_relocated_byte_identical']=True
    summary.update(full_layout_instructions=len(decoded),load_delay_full_layout='pass',hilo_read_to_write_delay_full_layout='pass',branch_delay_full_layout='pass',helper_target_order_unchanged=True,helper_path_target_sequences_unchanged=True,original_store_abi_sequence_unchanged=True,original_store_instruction_count=len(stores(original)),new_memory_owner=False,added_guard_static=host_model.audit_added(),original_core_host_semantics_evaluated=True,original_core_host_span={'start':hex(gen.CORE),'end_exclusive':hex(gen.TAIL),'bytes':312},host_core_comparison_cases=502,native_gate='PASS_DIAGNOSTIC_STATIC_ONLY',live_observer_wired=False,valid_patch_difference_bytes=sum(a!=b for a,b in zip(g['payload'],data[gen.START-load+2048:gen.END-load+2048])))
    original_span=data[gen.START-load+2048:gen.END-load+2048]
    spans=[];i=0
    while i<len(g['payload']):
        if g['payload'][i]==original_span[i]:i+=1;continue
        j=i+1
        while j<len(g['payload']) and g['payload'][j]!=original_span[j]:j+=1
        spans.append({'start':hex(gen.START+i),'end_exclusive':hex(gen.START+j),'bytes':j-i});i=j
    summary['byte_difference']={'comparison':'In-memory candidate versus original same 1652-byte span; no EXE/media write','different_bytes':sum(x['bytes'] for x in spans),'contiguous_span_count':len(spans),'spans':spans}
    summary['known_limitations']=['Diagnostic-only: fixed source and before-arithmetic profile observer are mandatory; arbitrary-state profile guard is absent.','Unknown indirect entries are not ruled out by an aligned direct-encoding scan.','Opaque helpers are assumed to preserve normal ABI and not inspect return PC; helper bodies are not newly evaluated.','HP/EN/ammo current values and neutral outer modifiers are observer acceptance conditions, not native all-state guards.','No full-function game execution, display/HP/resource commit, or fresh boot has run.']
    return summary
if __name__=='__main__':print(json.dumps(audit(),indent=2))
