# SPDX-License-Identifier: MIT
"""Replay-only verification and aggregate export; never launches the emulator."""
import argparse,hashlib,json,struct
from collections import Counter
from pathlib import Path
OBSERVER='787938446b02eb2b782f05e8965fad10e6792e40fb8af6fee6e277aff213876c'
CONTRACT='1d0fe2335874055d4889a609fc8196b4d7775635b5cb32b3e2a211205b806608'
CASES=('circle','square','preheld','chord')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def hashed(x):return sha(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def events(p):return [json.loads(l)for l in p.read_text().splitlines()]
def of(es,k):return [e for e in es if e['kind']==k]
def array(x):return [x[str(i)]for i in range(1,len(x)+1)]
def rng(es):return [(e['return_pc'],e['seed_before'],e['seed_after'],e['value'])for e in of(es,'rng_return')]
def validate_case(es,case):
    need(case in CASES and bool(es),'Known nonempty case')
    need([e['seq']for e in es]==list(range(1,len(es)+1)),'Event sequence coverage')
    need(all(a['frame']<=b['frame']for a,b in zip(es,es[1:])),'Frame order')
    need(not of(es,'observer_error'),'Observer error')
    need(len(of(es,'snapshot_restored'))==1 and of(es,'snapshot_restored')[0]['frame']==0,'Single restore')
    done=of(es,'slice_complete');need(len(done)==1 and done[0]is es[-1],'Single terminal completion')
    end=done[0];need(end['pending_after']=={},'Pending post-store')
    need(Counter(e['label']for e in of(es,'point'))==end['point_counts'],'Point count equality')
    need(len(of(es,'write'))==end['writes'],'Write count equality')
    completes=of(es,'input_case_complete');need(len(completes)==1,'One input case completion');c=completes[0]
    want=1 if case=='square'else 0
    for k in ('accepted','consumed','completed','input_local_writes'):need(c[k]==want,'Request lifetime '+k)
    need(c['empty']is True and c['case']==case,'Empty scoped request at completion')
    need(c['adapter_calls']==54*want and c['host_register_writes']==144*want and c['host_memory_writes']==3*want,'Adapter is request-dependent')
    need(len(of(es,'input_local_write'))==want and len(of(es,'request_consumed'))==want and len(of(es,'request_completed'))==want,'Lifetime event counts')
    need(len(of(es,'host_gpr_write'))==89*want and len(of(es,'host_pc_write'))==55*want and len(of(es,'host_vm_argument_write'))==3*want,'All adapter writes accounted')
    samples=of(es,'prompt_admission_sample');need(bool(samples),'Prompt observations required')
    expected_actions=([{'frame':0,'button':'SQUARE','down':True}]if case=='preheld'else [{'frame':30,'button':case.upper(),'down':True},{'frame':32,'button':case.upper(),'down':False}]if case in ('circle','square')else [{'frame':30,'button':'SQUARE','down':True},{'frame':30,'button':'UP','down':True},{'frame':32,'button':'SQUARE','down':False},{'frame':32,'button':'UP','down':False}])
    need([{k:e[k]for k in ('frame','button','down')}for e in of(es,'controller')]==expected_actions,'Exact controller timeline')
    need([e['frame']for e in samples]==list(range(31 if case in ('circle','square')else 120)),'Complete prompt poll coverage')
    if case=='square':
        x=of(es,'input_local_write')[0];q=x['context'];need(x['frame']==30 and x['before']==0x80 and x['after']==0xa0 and x['register']=='s0','Only local square→confirm OR')
        need((q['parameter'],q['opcode'],q['sub'],q['mode'],q['menu'],q['row'],q['choice'],q['depth'])==(0x80011d56,0x51,1,0,11,0,0,6),'Admission context')
        need(q['identity']and q['synthetic']==0 and array(q['raw'])==array(q['mapped'])==[0x80,0x80,0],'Fresh lone physical+mapped square')
        need(any(e['frame']<30 and e['armed']and array(e['context']['raw'])[1]==array(e['context']['mapped'])[1]==0 for e in samples),'Release observed before admission')
        v=[e for e in of(es,'vm_return')if e['frame']==30];need([(e['state']['script_parameter'],e['value'])for e in v[:3]]==[(0x80011d56,0x5002),(0x80011d5f,0x5001),(0x80011dfc,0x6002)],'Original confirm semantic join route')
        ret=of(es,'input_original_return');need(len(ret)==1 and ret[0]['value']==0x5002 and ret[0]['restored'],'Input callee-saved restoration')
        consumed=of(es,'request_consumed')[0];need(consumed['frame']==494 and consumed['state']['script_parameter']==0x8001845f and consumed['state']['vm_depth']==7,'Correct adapter consume boundary')
        need(len(of(es,'adapter_call'))==len(of(es,'adapter_return'))==54,'Original adapter call pairs')
        need(Counter(e['name']for e in of(es,'adapter_call'))=={'limits':2,'phase-toggle':2,'attacker-en':2,'defender-en':2,'hp-enqueue':2,'drain':42,'side-end':2},'Unchanged consumer sequence counts')
    if case in ('circle','square'):
        need(end.get('stop_fetch')==0x800173b1 and end['frame']==(2379 if case=='circle'else 986),'Original outer-battle completion')
        for k,n in [('calculate_command_entry',1),('producer_entry',2),('commit_command_entry',1),('raw_hp_store',2),('normal_queue_add',2),('display_hp_store',42)]:need(end['point_counts'].get(k,0)==n,'Original battle count '+k)
        need(len(of(es,'request_empty_at_animation_return'))==1 and of(es,'request_empty_at_animation_return')[0]['empty'],'No request at animation return')
        need([end['state']['raw_hp0'],end['state']['raw_hp1']]==[564,474],'Final HP')
        need(len(of(es,'rng_entry'))==len(of(es,'rng_return'))==8,'Eight RNG pairs')
        for entry,ret in zip(of(es,'rng_entry'),of(es,'rng_return')):
            need((entry['ordinal'],entry['return_pc'],entry['seed_before'])==(ret['ordinal'],ret['return_pc'],ret['seed_before']),'RNG pairing')
            seed=(ret['seed_before']*0x41c64e6d+0x3039)&0xffffffff;need(ret['seed_after']==seed and ret['value']==(seed>>16)&0x7fff,'RNG source arithmetic')
    else:
        need(end['frame']==120 and len(samples)==120,'Full 120-frame negative observation')
        for k in ('calculate_command_entry','producer_entry','calculation_store','commit_command_entry','raw_hp_store'):need(end['point_counts'].get(k,0)==0,'Negative case started combat')
        need([end['state']['raw_hp0'],end['state']['raw_hp1']]==[900,800],'Negative case changed HP')
        if case=='preheld':
            need(not any(e['armed']for e in samples),'Preheld input must never arm')
            need(all(array(e['context']['raw'])[1]==array(e['context']['mapped'])[1]==0x80 for e in samples),'Held existed at every prompt observation')
        else:
            need(any(e['frame']==30 and array(e['context']['raw'])==array(e['context']['mapped'])==[0x1080,0x1080,0]for e in samples),'Actual square+up chord')
    return {'case':case,'frames':end['frame'],'request_accepted':c['accepted'],'request_consumed':c['consumed'],'request_completed':c['completed'],'empty_at_end':True,
            'host_writes':{'input_local_s0':c['input_local_writes'],'adapter_gpr_and_pc':c['host_register_writes'],'vm_argument':c['host_memory_writes']},
            'adapter_calls':c['adapter_calls'],'prompt_samples':len(samples),'calculation_commands':end['point_counts'].get('calculate_command_entry',0),'commit_commands':end['point_counts'].get('commit_command_entry',0),
            'rng_draws':len(rng(es)),'rng_sequence_sha256':hashed(rng(es)),'srand_entries':len(of(es,'srand_entry')),'final_seed':end['state']['rng_seed']}
def verify(base):
    base=Path(base);b=base/'battle-skip/square-input-prototype';private=b/'private';all_es={};out=[];initial=None;inputs=None
    for case in CASES:
        p=private/(case+'-01');r=json.loads((p/'run.json').read_text())
        need(r['returncode']==0 and not r['timed_out']and r['inputs_unchanged'],'Run status')
        need(r['frames_bound']==(2400 if case in ('circle','square')else 120),'Bounded scenario length')
        need(r['observer_sha256']==OBSERVER and r['contract_sha256']==CONTRACT and r['case']==case,'Source/case identity')
        if inputs is None:inputs=r['input_sha256']
        need(inputs==r['input_sha256'],'Same original sources')
        es=events(p/'events.jsonl');all_es[case]=es;v=validate_case(es,case);v['events_sha256']=sha((p/'events.jsonl').read_bytes());out.append(v)
        raw=(p/'initial.ram').read_bytes();need(len(raw)==0x200000,'Complete initial RAM')
        if initial is None:initial=raw
        need(initial==raw,'Same restored starting RAM')
    need(rng(all_es['circle'])==rng(all_es['square']),'Input changed battle RNG draws')
    a,bp=private/'circle-01',private/'square-01';comparisons={}
    regions={'scenario':(0x19141c,0x194594),'unit':(0x19a218,0x19a6b8),'pilot':(0x19a6b8,0x19ac28),'raw_robot':(0x19ac28,0x19b9c0),'state':(0x19b9c0,0x19c000),'contiguous_persistent':(0x19a218,0x19c000),'results':(0x13c108,0x13c118),'display_queue':(0x157428,0x157434),'sound_slots':(0x156a10,0x156a34)}
    for name in ['before-animation-1','animation-return-1','before-commit-1','after-commit-1','final']:
        x=(a/(name+'.ram')).read_bytes();y=(bp/(name+'.ram')).read_bytes();need(len(x)==len(y)==0x200000,'Complete RAM at boundary')
        rs={k:{'bytes':z-v,'equal':x[v:z]==y[v:z],'circle_sha256':sha(x[v:z]),'square_sha256':sha(y[v:z])}for k,(v,z)in regions.items()}
        need(rs['contiguous_persistent']['equal']and rs['sound_slots']['equal'],'Persistent/sound boundary mismatch')
        comparisons[name]={'full_ram_different_bytes':sum(u!=v for u,v in zip(x,y)),'circle_full_ram_sha256':sha(x),'square_full_ram_sha256':sha(y),'regions':rs}
    routes=[]
    for case in ('circle','square'):
        es=all_es[case];start=next(i for i,e in enumerate(es)if e['kind']=='vm_fetch'and e['fetch_pc']==0x80011e61)
        routes.append([(e['fetch_pc'],e['opcode'],e['subcode'])for e in es[start:]if e['kind']=='vm_fetch'])
    need(routes[0]==routes[1]and len(routes[0])==430,'Observed map/postbattle VM route')
    finals=[all_es[c][-1]['state']for c in ('circle','square')]
    differences=[k for k in finals[0]if finals[0][k]!=finals[1][k]];need(set(differences)=={'rng_seed','other_flags'},'Unexpected selected terminal-state mismatch')
    for r in finals:need(r['sound_queue_count']==0 and r['queue']==0 and r['side_flag']==0,'Terminal queues/side')
    preflight=json.loads((private/'preflight.json').read_text())
    for k,v in preflight.items():
        if isinstance(v,dict)and 'path'in v:need(hashlib.file_digest((base/v['path']).open('rb'),'sha256').hexdigest()==v['sha256'],'Original input changed '+k)
    need(sha((private/'frozen-01/observe_battle.lua').read_bytes())==OBSERVER and sha((private/'frozen-01/input_contract.lua').read_bytes())==CONTRACT,'Frozen executed source')
    return {'schema':'square-input-bounded-runtime-v1','game_runs':4,'failed_runs':0,'same_initial_ram_sha256':sha(initial),'cases':out,'comparisons':comparisons,
            'battle_rng_draw_sequence_identical':True,'post_animation_observed_vm_route':{'commands':430,'identical':True,'sha256':hashed(routes[0]),'all_vm_variants_observed':False},
            'selected_terminal_differences':{k:{'circle':finals[0][k],'square':finals[1][k]}for k in differences},
            'original_inputs_unchanged':True,'native_implementation':False,'scope':'Single saved counter-confirmation row; circle/square pair plus two 120-frame negative cases',
            'limits':['other menus/player attack prompt','physical controller repeat emission not seen in the preheld negative run','runtime restore/reset/cancel/repress and second-battle reuse','special battle types','complete SPU or full RAM equivalence']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();s=json.dumps(verify(a.base),indent=2)+'\n'
    if a.output:
        with a.output.open('x')as f:f.write(s)
    else:print(s,end='')
