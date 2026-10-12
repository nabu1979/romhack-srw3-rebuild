# SPDX-License-Identifier: MIT
"""Reduce two private read-only input observations to hashes and minimal facts."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

POINTS = {'prompt_input_entry':0x8006a72c,'prompt_input_return':0x8006ae70,
          'button_filter_entry':0x8006b64c,'button_filter_return':0x8006b7d0,
          'vm_handler_return':0x80069af4,'system_reset_entry':0x80069850,
          'descriptor_initial_hp_copy':0x80094e14,'descriptor_initial_maxhp_copy':0x80094e20,
          'calculation_store':0x80095758,'commit_damage_read':0x8009598c,
          'raw_index_read':0x80095a38,'raw_hp_store':0x80095a64,
          'normal_enqueue_entry':0x80064578,'enqueue_result1_decrement':0x800645fc,
          'enqueue_result0_decrement':0x80064650,'normal_queue_add':0x80064668,
          'normal_enqueue_return':0x8006468c,'display_step_entry':0x800d0c50,
          'display_queue_consume':0x800d0c84,'display_hp_store':0x800d0ce0,
          'display_hp_floor':0x800d0ce4,'kill_hp_zero':0x80095e04,'absorption_enqueue':0x800dbc5c}
EXPECTED_ACTIONS={'no-input':[], 'square-once':[
    {'frame':30,'button':'SQUARE','down':True}, {'frame':32,'button':'SQUARE','down':False}]}


def validate_enum_source(controller):
    if controller.get('button_enum_source_verified')!={'SQUARE':15,'CIRCLE':13}:
        raise ValueError('Missing or changed source-verified button enum')


def validate_manifest(run, original_hashes, observer_hash, actions):
    if run.get('returncode')!=0 or run.get('timed_out') is not False or run.get('inputs_unchanged') is not True:
        raise ValueError('Incomplete run or changed input')
    if run.get('frames_bound')!=120 or run.get('snapshot_restore') is not True:
        raise ValueError('Unexpected observation bound or restore contract')
    if run.get('observer_sha256')!=observer_hash:
        raise ValueError('Observer source no longer matches run')
    if run.get('actions')!=actions:
        raise ValueError('Changed control/input action sequence')
    if any(run.get('input_sha256',{}).get(k)!=v for k,v in original_hashes.items()):
        raise ValueError('Original source hash mismatch')


def validate_events(events, name):
    kinds={'observer_armed','snapshot_restored','raw_watch_contract','point','controller','sample','slice_complete'}
    if not events:
        raise ValueError('Empty event stream')
    if name not in EXPECTED_ACTIONS:
        raise ValueError('Unknown contrast run')
    last_frame=0
    for sequence,e in enumerate(events,1):
        if e.get('kind') not in kinds:
            raise ValueError('Missing or invalid event kind enum')
        if type(e.get('seq')) is not int or e['seq']!=sequence:
            raise ValueError('Invalid event ordering')
        if type(e.get('frame')) is not int or not last_frame<=e['frame']<=120:
            raise ValueError('Invalid event frame')
        last_frame=e['frame']
        if e['kind']=='point':
            if e.get('label') not in POINTS or e.get('pc')!=POINTS[e['label']]:
                raise ValueError('Changed observation PC or unknown label')
    kinds_count=Counter(e['kind'] for e in events)
    if any(kinds_count[k]!=1 for k in ['observer_armed','snapshot_restored','raw_watch_contract','slice_complete']):
        raise ValueError('Missing or repeated lifecycle event')
    counts=Counter(e['label'] for e in events if e['kind']=='point')
    if counts['prompt_input_entry']!=120 or counts['prompt_input_return']!=120:
        raise ValueError('Incomplete prompt observation')
    expected=122 if name=='square-once' else 120
    if counts['vm_handler_return']!=expected:
        raise ValueError('Unexpected VM observation count')
    actions=[{k:e[k] for k in ['frame','button','down']} for e in events if e['kind']=='controller']
    if actions!=EXPECTED_ACTIONS[name]:
        raise ValueError('Observed controller sequence changed')
    if [e['kind'] for e in events[:3]]!=['observer_armed','snapshot_restored','raw_watch_contract']:
        raise ValueError('Changed initial lifecycle ordering')
    if any(e['frame']!=0 for e in events[:3]) or events[0].get('snapshot_required') is not True:
        raise ValueError('Changed initial lifecycle contract')
    terminal=events[-1]
    if terminal['kind']!='slice_complete' or terminal['frame']!=120:
        raise ValueError('Incomplete terminal frame')
    if type(terminal.get('writes')) is not int or terminal['writes']!=0 or terminal.get('pending_after')!={}:
        raise ValueError('Observed writes or uncompleted after-store callbacks')
    if terminal.get('point_counts')!=dict(counts):
        raise ValueError('Terminal point counts do not match event stream')
    if any(type(n) is not int or n<=0 for n in terminal['point_counts'].values()):
        raise ValueError('Terminal point counts must be positive integers')
    baseline=events[1].get('state')
    validate_context(baseline)
    if baseline.get('script_parameter')!=0x80011d56 or baseline.get('opcode')!=0x51:
        raise ValueError('Unexpected restored prompt')
    if any(baseline.get(k)!=0 for k in PAD_FIELDS):
        raise ValueError('Restored input is not released')
    rawwatch=events[2]
    if any(rawwatch.get(k)!=v for k,v in {'base':baseline['raw_pointer'],'rows':256,'stride':30,'hp_offset':22}.items()):
        raise ValueError('Raw watcher contract changed')
    # Exact bounded coverage is intentional: these are two saved prompt contrasts,
    # not a validator for arbitrary gameplay traces. CPU work is frame 0..119.
    for frame in range(121):
        current=[e for e in events if e['frame']==frame]
        expected=[]
        if frame==0:expected+=['observer_armed','snapshot_restored','raw_watch_contract']
        if name=='square-once' and frame in [30,32]:expected+=['controller']
        if frame in [30,60,90,120]:expected+=['sample']
        if frame<120:
            expected+=['prompt_input_entry','prompt_input_return','vm_handler_return']
            if name=='square-once' and frame==30:
                expected+=['button_filter_entry','button_filter_return','vm_handler_return','vm_handler_return']
        else:expected+=['slice_complete']
        actual=[e['label'] if e['kind']=='point' else e['kind'] for e in current]
        if actual!=expected:
            raise ValueError('Missing, repeated, reordered, or wrongly framed observation')
        vm_ordinal=0
        for e in current:
            if e['kind'] in ['sample','slice_complete']:
                if e.get('state')!=baseline:
                    raise ValueError('Sample/terminal state differs from released prompt')
            if e['kind']!='point':continue
            state=e.get('state')
            validate_context(state)
            wanted=dict(baseline)
            square_frame=name=='square-once' and frame==30
            held_frame=name=='square-once' and frame==31
            for key in PAD_FIELDS:
                wanted[key]=0x80 if square_frame or (held_frame and key.endswith('held')) else 0
            label=e['label'];v0=e.get('gpr',{}).get('v0')
            if label=='prompt_input_return' and v0!=(0x5006 if square_frame else 0):
                raise ValueError('Changed prompt return')
            if label.startswith('button_filter_'):
                wanted.update(script_parameter=0x80011da8,opcode=0x52)
                # Exec hook is before JR; delay-slot ORI has not yet set 0x5000.
                if label=='button_filter_return' and v0!=7:
                    raise ValueError('Changed pre-delay-slot filter return')
            if label=='vm_handler_return':
                expected_route=[(0x80011d56,0x51,0x5006),(0x80011da8,0x52,0x5007),(0x80011d53,0x0a,0xd002)] if square_frame else [(0x80011d56,0x51,0)]
                pointer,opcode,result=expected_route[vm_ordinal]
                wanted.update(script_parameter=pointer,opcode=opcode)
                if v0!=result:raise ValueError('Changed VM route result')
                vm_ordinal+=1
            if state!=wanted:
                raise ValueError('Changed prompt route, input mask, or invariant state')


PAD_FIELDS=('pad_raw_edge','pad_raw_held','pad_mapped_edge','pad_mapped_held')


def validate_context(state):
    if not isinstance(state,dict):raise ValueError('Missing observed state')
    expected={'menu_id':11,'menu_row':0,'semantic_choice':0,'raw_hp0':900,'raw_hp1':800,
              'queue':0,'queue_n':0,'queue_done':0,'synthetic_input':0,'selector':1}
    if any(type(state.get(k)) is not int or state[k]!=v for k,v in expected.items()):
        raise ValueError('Changed observed prompt context')
    for key,address in [('result0',0x8013c110),('result1',0x8013c108)]:
        if state.get(key)!={'base':address,'flags':0,'d2':0,'d4':0,'tail':0}:
            raise ValueError('Result state changed')


def decode_state(ram):
    """Re-read the observer's public fields from the complete private RAM capture."""
    if len(ram)!=0x200000:raise ValueError('Invalid captured RAM extent')
    def u8(a):return ram[a&0x1fffff]
    def u16(a):return struct.unpack_from('<H',ram,a&0x1fffff)[0]
    def u32(a):return struct.unpack_from('<I',ram,a&0x1fffff)[0]
    out={k:f(a) for k,f,a in [
        ('raw_pointer',u32,0x8013bd34),('state_pointer',u32,0x8013bd3c),
        ('queue',u16,0x80157428),('side_flag',u32,0x80151450),
        ('queue_n',u8,0x8015742e),('queue_done',u8,0x80157431),
        ('script_parameter',u32,0x8013bf78),('opcode',u32,0x8013bf7c),
        ('menu_id',u8,0x8013c12c),('pad_raw_edge',u16,0x801557e2),
        ('pad_raw_held',u16,0x801557e4),('pad_mapped_edge',u16,0x801557f2),
        ('pad_mapped_held',u16,0x801557f4),('synthetic_input',u16,0x8013c06c),
        ('loop_flags',u32,0x80155800),('other_flags',u32,0x80156cb8),
        ('raw_hp0',u16,0x8019ad4c),('raw_hp1',u16,0x8019aed2)]}
    out['menu_row']=u8(0x80156168+out['menu_id'])
    out['semantic_choice']=u8(0x80152660+out['menu_row'])
    p=out['state_pointer']
    if 0x80000000<=p and p+0x13<=0x80200000:out['selector']=u8(p+0x12)
    for side,p in enumerate([0x8013c110,0x8013c108]):
        out[f'result{side}']={'base':p,'flags':u16(p),'d2':u16(p+2),'d4':u16(p+4),'tail':u16(p+6)}
    out['descriptor_hp']={f'{p:08x}':{'hp':u16(p+14),'max_hp':u16(p+16)}
                          for p in [0x8015a428,0x801557c0,0x8015d948,0x80156278]}
    return out


def validate_capture(capture,ram,event,frame):
    if capture.get('frame')!=frame or capture.get('pc')!=event.get('pc'):
        raise ValueError('Capture frame/PC does not match lifecycle event')
    if any(capture.get(k)!=v for k,v in {'width':320,'height':232,'bpp':0}.items()):
        raise ValueError('Capture geometry changed')
    if capture.get('state')!=event.get('state') or capture.get('state')!=decode_state(ram):
        raise ValueError('Capture, event, and RAM state do not agree')


def validate_ram_difference(a,b):
    if len(a)!=0x200000 or len(b)!=0x200000:
        raise ValueError('Invalid RAM extent')
    differences=[{'address':f'{i+0x80000000:08x}','no_input':x,'square_once':y}
                 for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    if differences != [
        {'address':'8015d6e7','no_input':36,'square_once':30},
        {'address':'8015d707','no_input':36,'square_once':30}]:
        raise ValueError('Unexpected state difference outside identified input repeat counters')
    return differences


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(root, origin):
    runs={}
    sources=json.loads((root.parent/'sources.json').read_text())
    validate_enum_source(sources['controller'])
    original_hashes={key:sha(origin/filename) for key, filename in
                     [('snapshot','final.snapshot'),('card1','new-card1.mcd'),('card2','new-card2.mcd')]}
    original_ram=(origin/'final.ram').read_bytes()
    observer_hash=sha(root.parent/'observe_battle.lua')
    for name in ('no-input','square-once'):
        p=root/name
        run=json.loads((p/'run.json').read_text())
        validate_manifest(run,original_hashes,observer_hash,EXPECTED_ACTIONS[name])
        for key, filename in [('snapshot','final.snapshot'),('card1','new-card1.mcd'),('card2','new-card2.mcd')]:
            if sha(origin/filename)!=run['input_sha256'][key]:
                raise ValueError('Original source no longer matches protected input')
            if sha(root/(name+'-inputs')/filename)!=run['input_sha256'][key]:
                raise ValueError('Disposable input changed')
        for key,filename in [('card1','new-card1.mcd'),('card2','new-card2.mcd')]:
            if sha(p/filename)!=run['input_sha256'][key]:
                raise ValueError('Output card changed')
        events=[json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
        validate_events(events,name)
        if not any(x['kind']=='slice_complete' for x in events):
            raise ValueError('Missing completion')
        counts=Counter(x['label'] for x in events if x['kind']=='point')
        forbidden=['calculation_store','raw_hp_store','system_reset_entry']
        if any(counts[x] for x in forbidden):
            raise ValueError('Unexpected producer, commit, or reset entry')
        initial=json.loads((p/'initial.json').read_text())
        final=json.loads((p/'final.json').read_text())
        initial_ram=(p/'initial.ram').read_bytes()
        if initial_ram!=original_ram:
            raise ValueError('Restored RAM does not match the original saved prompt')
        validate_capture(initial,initial_ram,events[1],0)
        validate_capture(final,(p/'final.ram').read_bytes(),events[-1],120)
        state=final['state']
        route=[{'frame':e['frame'],'script_parameter':f"{e['state']['script_parameter']:08x}",
                'return':f"{e['gpr']['v0']:04x}",
                'raw_edge':e['state']['pad_raw_edge'],'raw_held':e['state']['pad_raw_held'],
                'mapped_edge':e['state']['pad_mapped_edge'],'mapped_held':e['state']['pad_mapped_held']}
               for e in events if e['kind']=='point' and e['label']=='vm_handler_return' and e['frame']==30]
        runs[name]={'manifest':run,'point_counts':dict(counts),'frame30_vm_returns':route,
                    'final_state':state,'hashes':{n:sha(p/n) for n in ['initial.ram','initial.snapshot','initial.pixels','final.ram','final.pixels','events.jsonl']}}
    a=(root/'no-input/final.ram').read_bytes()
    b=(root/'square-once/final.ram').read_bytes()
    differences=validate_ram_difference(a,b)
    same_initial=all(runs['no-input']['hashes'][k]==runs['square-once']['hashes'][k]
                     for k in ['initial.ram','initial.snapshot','initial.pixels'])
    same_final=runs['no-input']['final_state']==runs['square-once']['final_state']
    same_pixels=runs['no-input']['hashes']['final.pixels']==runs['square-once']['hashes']['final.pixels']
    if not (same_initial and same_final and same_pixels):
        raise ValueError('Expected paired comparison did not hold')
    return {'scope':'menu 11, row 0, semantic choice 0, saved first enemy attack prompt; square press/release only',
            'new_dynamic_runs':2,'frames_per_run':120,'modified_game_state_artificially':False,
            'original_inputs_and_source_snapshot_cards_unchanged':True,'same_initial_state':same_initial,
            'same_observed_final_state':same_final,'same_final_capture_pixels':same_pixels,
            'full_ram_difference_bytes':len(differences),'ram_differences':differences,
            'difference_interpretation':'raw and mapped input repeat timer for bit 7, within 8005499C pad routine',
            'verdict':'No existing action conflict observed for this one prompt row and isolated short square press',
            'runs':runs}


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: summarize_probe.py PRIVATE_RUN_ROOT ORIGINAL_PROMPT_RUN')
    print(json.dumps(summarize(Path(sys.argv[1]),Path(sys.argv[2])),ensure_ascii=False,indent=2))
