# SPDX-License-Identifier: MIT
"""Private runtime reader; public output contains only numbers, hashes and findings."""
import argparse, hashlib, json, os, struct
from pathlib import Path
from contract import require, sha
HERE=Path(__file__).resolve().parent
VOICE=set(range(0x0d017a01,0x0d017a07))
INTRO_PIXEL_SHA='73d5e1430951de57d9510fcf466d807c207e3432da6d6868d131c17916fd25bf'
EXPECTED_SIGNALS={'natural':[1,2,3,4,5,7],'start-early':[7],'circle-middle':[1,2,7],'circle-held':[7],'start-late':[1,2,3,4,5,7]}

def read_run(label):
    require(label and all(c.isalnum() or c in '-_' for c in label),'Unsafe label')
    p=HERE/'private'/label
    run=json.loads((p/'run.json').read_text())
    suffix=label.split('-',1)[1] if '-' in label else ''
    require(suffix in EXPECTED_SIGNALS,'Unestablished bounded comparison case')
    source_roles={'observer':['observe.lua','source-versions/observe-v0-bootstrap.lua','source-versions/observe-v1-natural.lua'],
      'runner':['run_probe.py','source-versions/run-v1-natural.py'],'contract':['contract.py']}
    for role,names in source_roles.items():
        require(run['input_sha256'][role] in {sha((HERE/name).read_bytes()) for name in names},'Recorded source role/version missing: '+role)
    required={'events.jsonl','visual.bin','final.ram','final.json','final.pixels','initial.json','initial.pixels','card1.mcd','card2.mcd'}
    require(required <= set(run['output_sha256']),'Required output hash coverage missing')
    for pixel in p.glob('*.pixels'):
        require(pixel.name in run['output_sha256'] and pixel.with_suffix('.json').name in run['output_sha256'],'Capture hash coverage missing')
    for name,digest in run['output_sha256'].items():
        require(Path(name).name==name and name not in ('.','..'),'Unsafe manifest filename')
        require(sha((p/name).read_bytes())==digest,'Recorded output hash mismatch: '+name)
    events=[json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
    require(events and not any(e['kind']=='observer_error' for e in events),'Observer error or empty trace')
    require([e['seq'] for e in events]==list(range(1,len(events)+1)),'Event sequence broken')
    require(all(x['frame']<=y['frame'] for x,y in zip(events,events[1:])),'Frame order broken')
    require(run['returncode']==0 and not run['timed_out'] and run['inputs_unchanged'],'Failed/incomplete run')
    done=[e for e in events if e['kind']=='complete']
    require(len(done)==1 and events[-1] is done[0] and done[0]['reason']=='task15 cleared and 600 frames of episode introduction','Normal stop condition missing')
    clear=[e for e in events if e['kind']=='task15_registration' and e.get('callback')==0]
    require(len(clear)==1,'Expected exactly one opening cleanup registration')
    end=clear[0]['frame']
    def one(kind,predicate=lambda e:True):
        rows=[e for e in events if e['kind']==kind and predicate(e)]
        require(len(rows)==1,'Expected unique event: '+kind)
        return rows[0]
    cleanup_chain=[one('signal_write',lambda e:e['signal']==7),one('signal_read',lambda e:e['signal']==7),one('voice_stop_handler'),one('sound_enqueue',lambda e:e['command']==0x0e000000),clear[0],one('post_task15_registration',lambda e:e['callback']==0x800e6080),done[0]]
    require(all(x['seq']<y['seq'] for x,y in zip(cleanup_chain,cleanup_chain[1:])),'Signal7/stop/cleanup/introduction order')
    frame_rows=[e for e in events if e['kind']=='frame_state']
    require([e['frame'] for e in frame_rows]==list(range(1,done[0]['frame']+1)),'Missing/duplicate frame-state sample')
    require(frame_rows[0]['tick']==1 and all(y['tick']-x['tick'] in (0,1) for x,y in zip(frame_rows,frame_rows[1:])),'Missing/reversed display tick')
    require(all(e['tick']==clear[0]['tick'] for e in frame_rows if e['frame']>end),'Post-cleanup task reuse mixed into opening ticks')
    scoped=[e for e in events if e['frame']<=end]
    def selected(kind):return [e for e in scoped if e['kind']==kind]
    fields=('frame','tick','bgm')
    bgm=[{k:e[k] for k in fields} for e in selected('frame_state')]
    bgm_ticks={}
    for row in bgm:
        tick=row['tick']
        require(tick not in bgm_ticks or bgm_ticks[tick]==row['bgm'],'Conflicting repeated-tick BGM state')
        bgm_ticks[tick]=row['bgm']
    require([e['clip'] for e in selected('case_return')]==[e['signal'] for e in selected('signal_read') if 1<=e['signal']<=6],'Case-return clip coverage differs from voice signals')
    sounds=[e for e in scoped if e['kind']=='sound_enqueue']
    visual_bytes=(p/'visual.bin').read_bytes();size=4+0xa2c
    require(len(visual_bytes)%size==0,'Partial visual record')
    visual=[]; visual_ticks={}; duplicate_tick_conflicts=[]
    tick_by_frame={e['frame']:e['tick'] for e in selected('frame_state')}
    for o in range(0,len(visual_bytes),size):
        frame=struct.unpack_from('<I',visual_bytes,o)[0]
        digest=sha(visual_bytes[o+4:o+size]);visual.append((frame,digest))
        tick=tick_by_frame[frame]
        if tick in visual_ticks and visual_ticks[tick]!=digest:duplicate_tick_conflicts.append(tick)
        visual_ticks[tick]=digest
    require([f for f,h in visual]==list(range(1,end+1)),'Missing/duplicate visual frame sample')
    require(sorted(visual_ticks)==list(range(1,clear[0]['tick']+1)),'Missing visual task tick')
    require(not duplicate_tick_conflicts,'Conflicting repeated-tick visual state')
    captures={}
    for f in sorted(p.glob('*.pixels')):
        meta=json.loads(f.with_suffix('.json').read_text())
        if meta['frame']<=end:captures[f.stem]={'frame':meta['frame'],'sha256':sha(f.read_bytes())}
    result={'label':label,'mode':run['mode'],'patch_events':[{k:e[k] for k in ('frame','changed_bytes')} for e in events if e['kind']=='patch_applied'],'cleanup_frame':end,'final_frame':done[0]['frame'],'voice_commands':[e['command'] for e in sounds if e['command'] in VOICE],'all_voice_commands':[e['command'] for e in sounds if (e['command']>>24)==13],'expected_signals':EXPECTED_SIGNALS[suffix],
       'other_commands':[{k:e[k] for k in ('frame','command','ra')} for e in sounds if e['command'] not in VOICE],
       'signal_writes':[{k:e[k] for k in ('frame','tick','signal')} for e in selected('signal_write')],
       'signal_reads':[{k:e[k] for k in ('frame','tick','signal')} for e in selected('signal_read')],
       'case_returns':[{k:e[k] for k in ('frame','tick','clip','branch_argument','vm_depth','sp','ra')} for e in selected('case_return')],
       'input_matches':[{k:e[k] for k in ('frame','tick','effective_input','mask','pad_pressed','pad_held')} for e in selected('input_match')],
       'voice_stop_count':len(selected('voice_stop_handler')),'task15_clear_count_in_lifetime':len(clear),
       'cleanup_registration':{k:clear[0][k] for k in ('frame','tick','callback','ra','vm_argument','vm_depth')},
       'final_vm':{k:done[0][k] for k in ('vm_argument','vm_opcode','vm_depth','task15','pad_pressed','pad_held','bgm')},
       'final_pixel_sha256':sha((p/'final.pixels').read_bytes()),
       'bgm_api':[{k:e[k] for k in ('kind','a0','a1','a2','a3') if k in e} for e in events if e['kind'] in ('sequence_play','sequence_volume')],
       'bgm_frames':bgm,'visual_frames':visual,'visual_ticks':visual_ticks,'duplicate_tick_conflicts':duplicate_tick_conflicts,'captures':captures,'input_sha256':run['input_sha256'],
       'raw_event_sha256':sha((p/'events.jsonl').read_bytes()),'visual_stream_sha256':sha(visual_bytes)}
    return result

def compare(original,candidate):
    a,b=read_run(original),read_run(candidate)
    checks={}
    for k in ('bgm_api','voice_stop_count','final_vm','final_pixel_sha256','visual_ticks','duplicate_tick_conflicts'):
        checks[k]=a[k]==b[k]
    def without_frame(rows):return [{k:v for k,v in row.items() if k!='frame'} for row in rows]
    for k in ('signal_writes','signal_reads','case_returns','cleanup_registration'):
        aa=a[k] if isinstance(a[k],list) else [a[k]];bb=b[k] if isinstance(b[k],list) else [b[k]]
        checks[k+'_logical_tick']=without_frame(aa)==without_frame(bb)
    checks['other_command_order']=[(r['command'],r['ra']) for r in a['other_commands']]==[(r['command'],r['ra']) for r in b['other_commands']]
    checks['bgm_by_task_tick']={e['tick']:e['bgm'] for e in a['bgm_frames']}=={e['tick']:e['bgm'] for e in b['bgm_frames']}
    checks['duplicate_visual_ticks_consistent']=not a['duplicate_tick_conflicts'] and not b['duplicate_tick_conflicts']
    checks['cleanup_A2_04_contract']=all(r['cleanup_registration']['ra']==0x800ef84c and r['cleanup_registration']['vm_argument']==0x8018f060+0x32b7 for r in (a,b))
    checks['600_frames_after_cleanup']=all(r['final_frame']-r['cleanup_frame']==600 for r in (a,b))
    checks['candidate_target_voice_requests_zero']=b['voice_commands']==[]
    expected_voice=[0x0d017a00+e['signal'] for e in a['signal_reads'] if 1<=e['signal']<=6]
    checks['original_exact_requests_match_signal_reads']=a['all_voice_commands']==expected_voice
    checks['candidate_no_voice_enqueue_during_opening']=b['all_voice_commands']==[]
    checks['correct_run_modes']=a['mode']=='original' and b['mode']=='candidate'
    checks['exact_six_byte_patch_once']=a['patch_events']==[] and b['patch_events']==[{'frame':0,'changed_bytes':6}]
    checks['expected_signal_order']=all([e['signal'] for e in r['signal_writes']]==r['expected_signals'] and [e['signal'] for e in r['signal_reads']]==r['expected_signals'] for r in (a,b))
    checks['first_intro_pixels_match_established']=all(r['final_pixel_sha256']==INTRO_PIXEL_SHA for r in (a,b))
    checks['input_match_phase_equal']=without_frame(a['input_matches'])==without_frame(b['input_matches'])
    checks['single_signal7']=sum(e['signal']==7 for e in a['signal_writes'])==sum(e['signal']==7 for e in b['signal_writes'])==1
    checks['single_voice_stop']=a['voice_stop_count']==b['voice_stop_count']==1
    checks['original_clean_snapshot_shared']=a['input_sha256']['snapshot']==b['input_sha256']['snapshot']
    checks['source_observer_shared']=a['input_sha256']['observer']==b['input_sha256']['observer']
    checks['source_runner_contract_shared']=all(a['input_sha256'][k]==b['input_sha256'][k] for k in ('runner','contract'))
    checks['same_fixed_inputs']=all(a['input_sha256'][k]==b['input_sha256'][k] for k in ('exe','sce','disc','cue','bios','app','card1','card2'))
    checks['neutral_input_at_finish']=all(r['final_vm']['pad_pressed']==r['final_vm']['pad_held']==0 for r in (a,b))
    checks['known_episode_intro_wait']=all(r['final_vm']['vm_argument']==0x80016507 and r['final_vm']['vm_opcode']==0xd0 and r['final_vm']['vm_depth']==4 and r['final_vm']['task15']==0x800e6080 and r['final_vm']['bgm']['bank']==53 for r in (a,b))
    mismatches={}
    for k in ('bgm_frames','visual_frames'):
        left,right=a[k],b[k]
        mismatches[k]={'left_count':len(left),'right_count':len(right),'unequal_common':sum(x!=y for x,y in zip(left,right)),
            'first_unequal':next(({'index':i,'original':x,'candidate':y} for i,(x,y) in enumerate(zip(left,right)) if x!=y),None)}
    excluded=('bgm_frames','visual_frames','visual_ticks','captures','input_sha256')
    return {'checks':checks,'passed':all(checks.values()),'original':{k:v for k,v in a.items() if k not in excluded},
       'candidate':{k:v for k,v in b.items() if k not in excluded},'comparison_counts':mismatches,
       'timing':{'original_cleanup_vsync':a['cleanup_frame'],'candidate_cleanup_vsync':b['cleanup_frame'],'vsync_difference':a['cleanup_frame']-b['cleanup_frame'],'logical_tick_visual_count':len(a['visual_ticks']),'logical_tick_visual_sha256':sha(json.dumps(a['visual_ticks'],sort_keys=True).encode()),'candidate_logical_tick_visual_sha256':sha(json.dumps(b['visual_ticks'],sort_keys=True).encode()),'same_vsync_equality_required':False,'reason':'Two missing display updates coincide with original XA/CD activity; CD-wait causation is an inference. Compare actual task15 ticks and disclose Vsync differences.'},
       'original_capture_count':len(a['captures']),'candidate_capture_count':len(b['captures']),
       'scope':'Opening task15 lifetime for body/BGM; separate 600-frame post-cleanup episode-introduction check',
       'limit':'Separate BGM state and command-path preservation, not an audio audition or proof omitted XA clips lack mixed music'}

def fresh_result_path(name):
    dst=HERE/'results'/name
    require(dst.parent.resolve()==(HERE/'results').resolve() and dst.suffix=='.json','Numerical result output only')
    require(not os.path.lexists(dst),'Result must be fresh; refuse overwrite/symlink')
    return dst

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('original');p.add_argument('candidate');p.add_argument('--output',required=True);a=p.parse_args()
    dst=fresh_result_path(a.output)
    result=compare(a.original,a.candidate)
    with dst.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'passed':result['passed'],'checks':result['checks'],'counts':result['comparison_counts']},indent=2))
