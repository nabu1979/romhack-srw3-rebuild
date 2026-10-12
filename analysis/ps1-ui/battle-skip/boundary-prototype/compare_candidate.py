# SPDX-License-Identifier: MIT
"""Aggregate the bounded consumer prototype. No per-event records are exported."""
import argparse
from collections import Counter
import hashlib,json,struct
from pathlib import Path
from summarize_original import check,digest,rand,summarize
CANDIDATE_OBSERVER='19ddd81540a06fc95a0e27581db06e4bb4c6c1cb7640f75f93b64164aacd91d2'
TARGETS={'limits':0x800d700c,'phase-toggle':0x800d716c,'attacker-en':0x80064694,'defender-en':0x8006450c,'hp-enqueue':0x80064578,'drain':0x800d0b98,'side-end':0x800d7b60}
CALLEE_SAVED=('s0','s1','s2','s3','s4','s5','s6','s7','gp','sp','s8')

def load_events(root):return [json.loads(l)for l in(root/'events.jsonl').read_text().splitlines()]
def rng_journal(es):
    return [(e['return_pc'],e['seed_before'],e['seed_after'],e['value'])for e in es if e['kind']=='rng_return']
def selected_boundary(es,name):return next(e for e in es if e['kind']=='boundary'and e['name']==name)
def check_candidate(es,original):
    check([e['seq']for e in es]==list(range(1,len(es)+1)),'Candidate event sequence')
    check(all(a['frame']<=b['frame']for a,b in zip(es,es[1:])),'Candidate frame order')
    check(not any(e['kind']=='observer_error'for e in es),'Observer failed')
    check(es[-1]['kind']=='slice_complete'and es[-1].get('stop_fetch')==0x800173b1 and es[-1]['frame']==986,'Candidate normal outer return')
    check(es[-1]['pending_after']=={},'Candidate pending stores')
    point=Counter(e['label']for e in es if e['kind']=='point');check(dict(point)==es[-1]['point_counts'],'Candidate point count')
    for k,n in [('calculate_command_entry',1),('producer_entry',2),('calculation_store',2),('commit_command_entry',1),('raw_hp_store',2),('normal_queue_add',2),('display_hp_store',42)]:check(point[k]==n,'Candidate '+k)
    calls=[e for e in es if e['kind']=='adapter_call'];returns=[e for e in es if e['kind']=='adapter_return']
    check(len(calls)==len(returns)==54,'Adapter call count')
    check(Counter(e['name']for e in calls)==dict(limits=2,**{'phase-toggle':2,'attacker-en':2,'defender-en':2,'hp-enqueue':2,'drain':42,'side-end':2}),'Adapter callee mix')
    for i,(c,r)in enumerate(zip(calls,returns),1):
        check(c['ordinal']==r['ordinal']==i and c['name']==r['name']and c['side']==r['side'],'Adapter call pairing')
        check(c['target']==TARGETS[c['name']]and r['pc']==0x800d5660,'Adapter target/return')
        check(all(c['gpr'][n]==r['gpr'][n]for n in CALLEE_SAVED),'Callee saved register mismatch')
        check([r['state']['raw_hp0'],r['state']['raw_hp1']]==[900,800],'Adapter raw HP mutation')
        check([r['state']['result0']['d2'],r['state']['result1']['d2']]==[336,326],'Adapter commit result mutation')
    ending=[e for e in returns if e['name']=='side-end'];check([e['value']for e in ending]==[0x500b,0x5001],'Counter dispatch outcome')
    starts=[e for e in es if e['kind']=='adapter_start'];finished=[e for e in es if e['kind']=='adapter_finished'];check(len(starts)==len(finished)==1,'Adapter lifetime')
    st,fin=starts[0],finished[0]
    check(st['gpr']['ra']==fin['return_pc']==0x800d4708,'Subdispatcher return ownership')
    check(all(fin['gpr'][n]==(0x6001 if n=='v0'else v)for n,v in st['gpr'].items()),'GPR restoration')
    writes=[e for e in es if e['kind']=='host_gpr_write'];pcs=[e for e in es if e['kind']=='host_pc_write'];mem=[e for e in es if e['kind']=='host_vm_argument_write']
    check(len(writes)==89 and len(pcs)==55 and len(mem)==3,'Exact host write counts')
    check([e['after']for e in pcs]==[e['target']for e in calls]+[0x800d4708],'Only original callee PCs and original return')
    check(all(e['address']==0x8013bf78 for e in mem),'Only VM argument memory writes')
    check([e['after']for e in mem]==[0x801606db,0x801636db,0x8001845f],'VM argument adapter sequence')
    for n in ('hi','lo'):check([e for e in writes if e['register']==n][-1]['after']==st[n],'HI/LO restored')
    check(fin['host_register_writes']==144 and fin['host_memory_writes']==3,'Host write totals')
    original_rng=rng_journal(original);candidate_rng=rng_journal(es)
    check(len(candidate_rng)==8 and candidate_rng==original_rng,'Battle RNG draw sequence differs')
    check(all(rand(a)==(b,v)for _,a,b,v in candidate_rng),'LCG integrity')
    post=[]
    for rows in (original,es):
        k=next(i for i,e in enumerate(rows)if e['kind']=='vm_fetch'and e['fetch_pc']==0x80011e61)
        post.append([(e['fetch_pc'],e['opcode'],e['subcode'])for e in rows[k:]if e['kind']=='vm_fetch'])
    check(post[0]==post[1]and len(post[0])==430,'Post-animation observed normal-fetch route differs')
    a,b=original[-1]['state'],es[-1]['state']
    differing=[k for k in a if a[k]!=b[k]];check(set(differing)=={'rng_seed','other_flags'},'Additional selected terminal state difference')
    return {'normal_return':True,'original_callee_calls':54,'drain_calls':42,'side_end_calls':2,'raw_hp_store_calls':2,
            'host_writes':{'gpr':89,'pc':55,'vm_argument_pointer':3,'code':0,'raw_hp':0,'damage':0,'rng_seed_or_clock':0},
            'registers_restored':True,'native_implementation':False,'square_input_connected':False,
            'rng':{'same_ordered_draws':True,'draw_count':8,'calculation_draws':4,'setup_script_draws':4,
                   'sequence_sha256':digest(json.dumps(candidate_rng,separators=(',',':')).encode()),
                   'srand_entry_counts':[sum(e['kind']=='srand_entry'for e in q)for q in(original,es)],
                   'final_seeds':[a['rng_seed'],b['rng_seed']],
                   'post_srand_write_direct_coverage':False},
            'post_animation_normal_fetches':{'count':430,'identical':True,'sha256':digest(json.dumps(post[0],separators=(',',':')).encode()),'all_vm_fetch_variants_covered':False},
            'selected_terminal_differences':{k:{'original':a[k],'candidate':b[k]}for k in differing},
            'sound_command_enqueue_counts':[sum(e['kind']=='sound_enqueue'for e in q)for q in(original,es)],
            'sound_queue_zero_at_end':a['sound_queue_count']==b['sound_queue_count']==0,
            'completion_frames':[original[-1]['frame'],es[-1]['frame']],'frame_reduction':original[-1]['frame']-es[-1]['frame']}

def compare(base):
    base=Path(base);b=base/'battle-skip/boundary-prototype';original=b/'private/original-observe-01';candidate=b/'private/candidate-consumers-02'
    summarize(base) # Revalidate original and unchanged protected inputs.
    r=json.loads((candidate/'run.json').read_text());o=json.loads((original/'run.json').read_text())
    check(r['returncode']==0 and not r['timed_out']and r['inputs_unchanged'],'Candidate run failure')
    check(r['input_sha256']==o['input_sha256']and r['actions']==o['actions'],'Different source state or input')
    check(r['observer_sha256']==CANDIDATE_OBSERVER==digest((b/'private/frozen-candidate-02/observe_battle.lua').read_bytes()),'Candidate frozen source')
    oes=load_events(original);ces=load_events(candidate);out=check_candidate(ces,oes)
    check((original/'initial.ram').read_bytes()==(candidate/'initial.ram').read_bytes(),'Different restored full RAM')
    regions={'scenario_block':(0x19141c,0x194594),'unit_rows':(0x19a218,0x19a6b8),'pilot_rows':(0x19a6b8,0x19ac28),
             'raw_robot_rows':(0x19ac28,0x19b9c0),'state_header':(0x19b9c0,0x19bacc),'state_rows_to_palette':(0x19baca,0x19c000),
             'state_to_prior_observed_unpack_max':(0x19b9c0,0x19c262),'contiguous_unit_pilot_robot_state':(0x19a218,0x19c000),
             'result_records':(0x13c108,0x13c118),'display_queues_counters_limits':(0x157428,0x157434),'hit_scheduler':(0x15d730,0x15d830)}
    comparisons={}
    for name in ['before-animation-1','animation-return-1','before-commit-1','after-commit-1','final']:
        a=(original/(name+'.ram')).read_bytes();c=(candidate/(name+'.ram')).read_bytes();check(len(a)==len(c)==0x200000,'Full RAM required')
        rs={}
        for key,(start,end)in regions.items():
            aa,cc=a[start:end],c[start:end]
            rs[key]={'start':0x80000000+start,'bytes':end-start,'original_sha256':digest(aa),'candidate_sha256':digest(cc),'different_bytes':sum(x!=y for x,y in zip(aa,cc))}
        check(rs['contiguous_unit_pilot_robot_state']['different_bytes']==0,'Persistent contiguous region differs')
        comparisons[name]={'original_full_ram_sha256':digest(a),'candidate_full_ram_sha256':digest(c),'full_ram_different_bytes':sum(x!=y for x,y in zip(a,c)),'regions':rs}
    prompt_reseeds=[e for e in oes if e['kind']=='srand_entry'and e['frame']<30]
    check(len(prompt_reseeds)==30 and all(e['argument']==33468+e['frame']for e in prompt_reseeds),'Prompt wait time reseeding baseline')
    out.update({'schema':'bounded-battle-consumer-prototype-v1','total_game_processes':3,'successful_original_runs':1,'successful_candidate_runs':1,'aborted_pre_adapter_guard_runs':1,
                'input_sources_unchanged':True,'observer_sha256':CANDIDATE_OBSERVER,'comparisons':comparisons,
                'prompt_wait_reseed':{'observed_frames':30,'first_argument':prompt_reseeds[0]['argument'],'last_argument':prompt_reseeds[-1]['argument'],'advances_with_wait':True},
                'qualification':'One ordinary live attack+counter exchange only. Full RAM, final seed and presentation flag differ; no all-state or complete audio equivalence claim.'})
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();out=json.dumps(compare(a.base),indent=2)+'\n'
    if a.output:
        with a.output.open('x')as f:f.write(out)
    else:print(out,end='')
