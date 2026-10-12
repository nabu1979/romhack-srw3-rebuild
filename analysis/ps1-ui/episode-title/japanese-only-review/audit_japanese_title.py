#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent, read-only audit of recorded Japanese-only title captures.
No emulator launch, producer imports, game modification, or public game bytes.
"""
import argparse, collections, hashlib, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
PRO=ROOT/'episode-title/japanese-only-prototype'
RUN=PRO/'private/preview-02'
REF=ROOT/'episode-title/native-map-overlay/private/native-01'
BUILD=REF.parent/'build-01'
# Half-open screen coordinates. The upper-left title is separated from the
# original Japanese title at the right/lower screen. Never mask the ship.
ENGLISH_ROI=(0,0,320,64)
JAPANESE_ROI=(160,112,320,208)

def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def obj(p):return json.loads(Path(p).read_text())
def rows(p):return [json.loads(s)for s in Path(p).read_bytes().splitlines()]
def one(es,k,**kv):
    found=[e for e in es if e['kind']==k and all(e.get(a)==b for a,b in kv.items())]
    need(len(found)==1,'unique '+k+' '+str(kv));return found[0]
def patch_gate(before,after):
    expected={i*14+j:old for i,w in [(13,16),(22,80),(24,112)]for j,old in [(6,w),(7,24)]}
    need(len(before)==len(after)==65*14,'sprite group size')
    delta={i:(a,b)for i,(a,b)in enumerate(zip(before,after))if a!=b}
    need(delta=={i:(old,0)for i,old in expected.items()},'exact six width/height edits')
    for i in (13,22,24):need(int.from_bytes(before[i*14+2:i*14+4],'little')==2,'English palette identity')
    return delta

def pixel_gate(a,b):
    need(a.shape==b.shape==(232,320),'native capture shape')
    diff=a!=b;x0,y0,x1,y1=ENGLISH_ROI
    outside=diff.copy();outside[y0:y1,x0:x1]=False
    need(not np.any(outside),'pixels outside fixed English ROI')
    x0,y0,x1,y1=JAPANESE_ROI
    need(np.array_equal(a[y0:y1,x0:x1],b[y0:y1,x0:x1]),'original Japanese title pixels')
    yy,xx=np.nonzero(diff)
    return {'different_pixels':int(diff.sum()),'bbox':None if not len(xx)else [int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1]}

def pixels(d,n):
    m=obj(d/(n+'.json'));need((m['width'],m['height'],m['bpp'])==(320,232,0),'capture encoding')
    b=(d/(n+'.pixels')).read_bytes();need(len(b)==320*232*2,'capture bytes')
    return np.frombuffer(b,dtype='<u2').reshape(232,320),m

def hold_gate(es):
    ld=one(es,'title_hold_loaded');co=one(es,'title_hold_load_committed');end=one(es,'title_hold_complete')
    dd=[e for e in es if e['kind']=='title_hold_decrement']
    need(ld['delay_operand']==180 and ld['counter_value']==co['actual']==179,'hold operand/store')
    need([(e['ordinal'],e['before'],e['after'])for e in dd]==[(i,180-i,179-i)for i in range(1,180)],'hold countdown')
    need(end['decrement_steps']==179 and end['frame']-ld['frame']==end['elapsed_vsyncs']==180,'hold duration')
    need(all(e['object']==ld['object']for e in dd+[co,end]),'hold same object')
    return {'operand':180,'stored_counter':179,'decrements':179,'elapsed_vsyncs':180,'load_frame':ld['frame'],'resume_frame':end['frame']}

def event_gate(es,ref):
    need([e['seq']for e in es]==list(range(1,len(es)+1)),'event sequence')
    need(not any(e['kind']=='observer_error'for e in es),'observer errors')
    plain=[e for e in es if e['kind']not in ('english_sprite_patch','title_root_ended','english_resource_released')]
    need(len(plain)==len(ref),'baseline event count')
    fields=['kind','frame','ordinal','fetch_pc','opcode','job_pc','argument','signal_argument','object','state','command','a1','ra','return_value','slot','address','value','before','actual','placement_kind','script_pc','delay_operand','counter_value','after','decrement_steps','elapsed_vsyncs','loaded_frame']
    for i,(a,b)in enumerate(zip(plain,ref)):
        for k in fields:need(a.get(k)==b.get(k),f'baseline semantic event {i+1}/{a["kind"]}/{k}')
    end=one(es,'complete');setup=one(es,'first_map_loop_setup');post=one(es,'post_setup_input_sample')
    need(es[-1]is end and end['reason']=='first map-loop setup plus one VSync','terminal boundary')
    need(end['injected_write_bytes']==6 and end['native_exe_verified']and end['native_job_verified'],'six-byte natural load')
    need(end['frame']==setup['frame']+1==post['frame'],'setup+1 stop')
    need(post['host_circle_override_cleared']and post['pad_held']==post['pad_pressed']==0,'input release')
    need(setup['state']['vm_argument']==0x80010d03 and setup['state']['vm_opcode']==0x84 and end['state']['vm_depth']==0,'map-loop semantics')
    hold=hold_gate(es)
    fetch=lambda p:one(es,'selected_vm_fetch',fetch_pc=p)
    chain=[fetch(0x80010c87),one(es,'signal_set',signal_argument=20),one(es,'signal_set',signal_argument=21),one(es,'signal_set',signal_argument=4,object=0x801c1b07),one(es,'signal_set',signal_argument=0,object=0x801c1ada),fetch(0x80010c8c),fetch(0x80010cc8),one([e for e in es if fetch(0x80010cc8)['seq']<e['seq']<fetch(0x80010ccd)['seq']],'selected_vm_fetch',fetch_pc=0x8001710f),fetch(0x80010ccd),setup,end]
    need(all(a['seq']<b['seq']for a,b in zip(chain,chain[1:])),'sync/event/return chain')
    placements=[e for e in es if e['kind']in ('generated_placement','existing_placement')]
    commits=[e for e in es if e['kind']=='placement_committed']
    need(collections.Counter(e['kind']for e in placements)=={'generated_placement':16,'existing_placement':9}and len(commits)==25,'25 placements')
    for a,b in zip(placements,commits):
        need(b['seq']==a['seq']+1 and b['cpu_pc']==0x800a5c20 and b['placement_kind']==a['kind'],'delay-slot committed placement')
        need(all(a[k]==b[k]for k in ['ordinal','slot','address','value'])and b['actual']==a['value'],'placement store')
    sound=[e for e in es if e['kind']=='sound_enqueue'];need(not any(e['command']==0x0d017001 for e in sound),'title voice absent')
    need(one(es,'title_voice_return')['return_value']==0x6001,'voice return')
    idle=one(es,'title_audio_wait_pass')['state'];need([idle[k]for k in ['queue_count','cd_pending','cd_state']]==[0,0,2],'audio idle')
    for k in ('bgm_sequence_play','bgm_sequence_volume'):
        args=lambda stream:[tuple(e['gpr'][x]for x in ('a0','a1','a2','a3'))for e in stream if e['kind']==k]
        need(args(es)==args(ref),'BGM arguments '+k)
    return {'baseline_semantic_events_matched':len(plain),'new_observer_events':3,'hold':hold,'sync_order':['14','15','cleanup4','0','VM return'],'frames':{hex(e['fetch_pc']):e['frame']for e in chain if 'fetch_pc'in e},'map_setup_frame':setup['frame'],'stop_frame':end['frame'],'generated_placements':16,'existing_placements':9,'committed_stores':25,'all_sound_commands_matched':len(sound),'dedicated_title_voice_commands':0,'audio_waveform_checked':False}

def audit():
    r=obj(RUN/'run.json');base=obj(REF/'run.json')
    contract={'returncode':0,'timed_out':False,'inputs_unchanged':True,'ram_injection':True,'ram_write_bytes':6,'native_media_unchanged':True,'prototype_only':True,'pc_or_register_writes':0,'snapshot_restore':False,'external_executable':False,'emulator_launch_count':1}
    for k,v in contract.items():need(r.get(k)==v,'run '+k)
    need(r['input_sha256']==r['after_sha256'],'protected input hashes')
    shared=set(base['input_sha256'])-{'observer','entry_observer','runner'}
    need(all(base['input_sha256'][k]==r['input_sha256'][k]for k in shared),'same baseline media/runtime inputs')
    for key,p in [('disc',BUILD/'srw3.bin'),('exe',BUILD/'boot.exe'),('job',BUILD/'MAP_EFF.BIN'),('sce',BUILD/'3_SCE.BIN'),('observer',PRO/'public/observe_native.lua'),('runner',PRO/'public/run_preview.py'),('entry_observer',PRO/'public/observe_entry.lua')]:need(digest(p)==r['input_sha256'][key],'current source/media '+key)
    source=(PRO/'public/observe_native.lua').read_text()
    need(source.count('mem:writeU8At(')==1 and all(s not in source for s in ('writeU16','writeU32','loadSaveState','loadExe')),'single byte-write API/no alternate injection')
    need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',source),'no CPU register writes')
    need((RUN/'loaded-exe.payload').read_bytes()==(REF/'loaded-exe.payload').read_bytes()==(BUILD/'boot.exe').read_bytes()[2048:],'same natural EXE')
    need((RUN/'loaded-job.bin').read_bytes()==(REF/'loaded-job.bin').read_bytes()==(BUILD/'MAP_EFF.BIN').read_bytes(),'same natural title job')
    es=rows(RUN/'events.jsonl');ref=rows(REF/'events.jsonl');event=event_gate(es,ref)
    patch=one(es,'english_sprite_patch');before=(RUN/'sprite-definitions-before.bin').read_bytes();after=(RUN/'sprite-definitions-after.bin').read_bytes();delta=patch_gate(before,after)
    need(patch['changed_bytes']==6 and patch['job_program_changed']is False,'recorded patch')
    start=patch['sprite_base']-0x80000000
    failed=PRO/'private/preview-01';oldrun=obj(failed/'run.json');oldes=rows(failed/'events.jsonl')
    need(oldrun['returncode']==3 and not oldrun['timed_out'] and oldrun['input_sha256']==oldrun['after_sha256'],'first attempt bounded guard failure')
    error=one(oldes,'observer_error');need(error['frame']==10553 and 'English resource geometry changed unexpectedly'in error['error'],'first attempt known guard failure')
    need(digest(PRO/'private/executed-source-01/observe_native.lua')==oldrun['input_sha256']['observer'],'frozen failed observer identity')
    need(before==(failed/'sprite-definitions-before.bin').read_bytes() and after==(failed/'sprite-definitions-after.bin').read_bytes(),'same six-byte proposal across attempts')
    root_end=one(es,'title_root_ended');released=one(es,'english_resource_released')
    need(root_end['job_pc']==0x801c1adc and root_end['seq']<released['seq']<one(es,'selected_vm_fetch',fetch_pc=0x80010c8c)['seq'],'resource release follows root end and precedes title return')
    need(released['group']==2 and released['first']==65535 and released['count']==0 and released['after_root_end'],'observed resource release markers')
    ram=[]
    for n in ['title-return','event-call','event-return','loop-setup','final']:
        a=(RUN/(n+'.ram')).read_bytes();b=(REF/(n+'.ram')).read_bytes();need(len(a)==len(b)==0x200000,'RAM size')
        need(a[0x1533ae:0x1533b0]==b'\xff\xff' and a[0x1533ee:0x1533f0]==b'\0\0','group2 released at '+n)
        need(a[0x19a218:0x19c000]==b[0x19a218:0x19c000],'unit/raw/state 7656 bytes '+n)
        ram.append({'checkpoint':n,'unit_state_equal_bytes':7656,'unit_state_sha256':sha(a[0x19a218:0x19c000]),'whole_ram_differing_bytes':sum(x!=y for x,y in zip(a,b))})
    names=sorted(p.stem for p in RUN.glob('video-*.json'));need(names==sorted(p.stem for p in REF.glob('video-*.json'))and len(names)==212,'same 212 dense samples')
    visual=[];previous=None
    for n in names:
        a,ma=pixels(REF,n);b,mb=pixels(RUN,n);need(ma['frame']==mb['frame']and ma['state']==mb['state'],'same sample time/state')
        if previous is not None:need(mb['frame']==previous+2,'two VSync cadence')
        previous=mb['frame'];v=pixel_gate(a,b);v.update(sample=n,frame=mb['frame']);visual.append(v)
        if mb['frame']-visual[0]['frame']>=132:need(np.array_equal(a[:,160:],b[:,160:]),'entire right half including vertical Japanese trail')
        need((RUN/(n+'.map-palette')).read_bytes()==(REF/(n+'.map-palette')).read_bytes()==(REF/'before-title.map-palette').read_bytes(),'same map palette')
        need((RUN/(n+'.title-palette')).read_bytes()==(REF/(n+'.title-palette')).read_bytes(),'same title palette')
    for n in ['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']:
        a,ma=pixels(REF,n);b,mb=pixels(RUN,n);need(np.array_equal(a,b)and ma['frame']==mb['frame'],'exact boundary image '+n)
    need((RUN/'opening/events.jsonl').read_bytes()==(REF/'opening/events.jsonl').read_bytes(),'opening entire event stream')
    oe=rows(RUN/'opening/events.jsonl');oc=one(oe,'complete');need(oc['draw_calls']==2387 and oc['logical_steps']==2447,'opening counts')
    initial_pixels=(failed/'title-0300.pixels').read_bytes();need(initial_pixels==(RUN/'title-0300.pixels').read_bytes(),'initial +300 capture equals completed run full screen')
    raw=np.frombuffer(initial_pixels,dtype='<u2').reshape(232,320);rgb=np.stack([((raw>>i)&31)*255//31 for i in [0,5,10]],axis=2).astype(np.uint8)
    need(np.array_equal(np.asarray(Image.open(failed/'early-full-title.png').convert('RGB')),rgb),'initial delivered PNG matches completed capture pixels')
    boxes=[v['bbox']for v in visual if v['bbox']];need(boxes,'visible English removed')
    bounds=[min(b[0]for b in boxes),min(b[1]for b in boxes),max(b[2]for b in boxes),max(b[3]for b in boxes)]
    return {'schema':1,'result':'PASS for completed first-episode RAM preview; initial observer-lifetime failure retained','auditor_game_launches':0,'producer_game_launches':2,'first_attempt':{'result':'stopped by overlong resource guard after normal root cleanup','stop_frame':10553,'injected_bytes':6,'frozen_source_sha256':oldrun['input_sha256']['observer']},'resource_lifetime':{'root_end_frame':root_end['frame'],'release_observed_frame':released['frame'],'group2_first_after_release':'0xffff','group2_count_after_release':0,'guard_scope':'table equality while root job remains active; release markers observed afterward'},'media_mutations':0,'source_sha256':digest(Path(__file__)),'run_sha256':digest(RUN/'run.json'),'events_sha256':digest(RUN/'events.jsonl'),'sprite_patch':{'bytes':6,'group':2,'indices':[13,22,24],'base':hex(patch['sprite_base']),'changes':[{'ram_address':hex(patch['sprite_base']+i),'before':a,'after':b}for i,(a,b)in delta.items()]},'runtime':event,'visual':{'samples':len(visual),'interval_vsyncs':2,'english_roi_half_open':list(ENGLISH_ROI),'japanese_roi_half_open':list(JAPANESE_ROI),'all_pixels_outside_english_roi_equal':True,'all_japanese_roi_pixels_equal':True,'right_half_full_height_equal_from_relative_vsync':132,'right_half_full_height_equal_sample_count':sum(v['frame']-visual[0]['frame']>=132 for v in visual),'aggregate_difference_bbox':bounds,'samples_with_difference':len(boxes),'first_difference_frame':next(v['frame']for v in visual if v['bbox']),'last_difference_frame':next(v['frame']for v in reversed(visual)if v['bbox']),'boundary_images_exactly_equal':7,'initial_preview_png_matches_completed_run_full_screen':True,'initial_preview_png_sha256':digest(failed/'early-full-title.png'),'representative_samples':[v for v in visual if v['frame']-visual[0]['frame']in (0,180,240,300,330,390,422)],'all_sample_comparison_sha256':sha(json.dumps(visual,sort_keys=True).encode())},'ram_comparisons':ram,'opening':{'all_events_byte_equal':True,'callbacks':2387,'logical_updates':2447},'limits':['RAM-only comparison, not a native-media patch or adoption decision','One proposal and controller schedule; two cold boots, with the first stopped by an observer guard; no all-episode, cancel/skip, save/load, or hardware proof','Every-second-VSync captures; unsampled parity not inspected','Audio command path and BGM arguments only; video is silent, no waveform/listening validation','Full RAM differs; only declared sprite edits and selected gameplay state equality are established']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();need(not a.output.exists(),'fresh report')
    result=audit();a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('PASS: recorded Japanese-only preview; no emulator launched')
