#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate the bounded runtime candidate without launching another game."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np

from check_runtime import check_events, fetch, one, rows
from check_fade_model import PATCH46, PATCH47
from preview_contract import BASE, HERE, ROOT, digest, need
from render_av import rgb


def run(d, output=None):
    d = Path(d).resolve()
    reference = ROOT/'episode-title/japanese-title-audio/private/av-01'
    r = json.loads((d/'run.json').read_text())
    need(r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Successful run with protected inputs unchanged')
    need(r['ram_write_bytes']==182 and r['pc_or_register_writes']==0 and not r['snapshot_restore'],'Exact disclosed RAM write operations')
    for key,name in [('runner','run_preview.py'),('observer','observe_native.lua'),('entry_observer','observe_entry.lua')]:
        need(digest(HERE/name)==r['input_sha256'][key],'Executed source '+key)
    need((d/'loaded-exe.payload').read_bytes()==(BASE/'boot.exe').read_bytes()[2048:],'Natural whole EXE')
    need((d/'loaded-job.bin').read_bytes()==(BASE/'MAP_EFF.BIN').read_bytes(),'Natural whole title job')
    es, ref = rows(d), rows(reference)
    timeline = check_events(es,ref)
    final = one(es,'complete')
    need(final['fade_word_write_operations']==44 and final['fade_byte_write_operations']==176 and final['fade_changed_byte_operations']==80,'Exact temporary patch and restoration writes')
    active = None
    expected = {0x80010C7E:3,0x801C182F:2,0x80010C90:3}
    site_calls = {a:0 for a in expected}
    for e in es:
        if e['kind']=='fade_patch_applied':
            need(active is None and e['site'] in expected,'No overlap and exact sites')
            active = e['site']; site_calls[active] += 1
        elif e['kind']=='fade_handler_return':
            need(e['site']==active and e['flags']&0x2001==1,'Display enabled and fade upload disabled at yield')
        elif e['kind']=='fade_patch_restored':
            need(e['site']==active and e['reason']=='normal-return','Normal per-call restore')
            active = None
    need(active is None and site_calls==expected,'All eight handler calls restored')
    for stem in ['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']:
        b=(d/(stem+'.ram')).read_bytes()
        for a,(original,_) in (PATCH46|PATCH47).items():
            need(struct.unpack_from('<I',b,a&0x1FFFFFFF)[0]==original,'Original handler instruction at '+stem)
    project = lambda data:[(x['job_pc'],x['object'],x['object_script'],x['opcode'],x['argument']) for x in data if x['kind']=='title_job_node']
    need(project(es)==project(ref) and len(project(es))==95,'Exact 95 title nodes and cleanup order')
    project_enqueue = lambda data:[tuple(x['gpr'][k] for k in ['a0','a1','a2','a3','ra']) for x in data if x['kind']=='job_enqueue']
    need(project_enqueue(es)==project_enqueue(ref),'Exact job enqueue identities/order')
    need([e['fetch_pc'] for e in es if e['kind']=='main_vm_fetch']==[e['fetch_pc'] for e in ref if e['kind']=='main_vm_fetch'],'Original main VM fetch order')
    a=(d/'sprite-definitions-before.bin').read_bytes(); b=(d/'sprite-definitions-after.bin').read_bytes()
    changed=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    need(changed==[i*14+n for i in [13,22,24] for n in [6,7]],'Only original six English geometry bytes')
    need(a==(reference/'sprite-definitions-before.bin').read_bytes() and b==(reference/'sprite-definitions-after.bin').read_bytes(),'Same whole Japanese sprite resource')
    gameplay=[]
    for stem in ['before-title','event-call']:
        x=(d/(stem+'.ram')).read_bytes();y=(reference/(stem+'.ram')).read_bytes()
        need(x[0x19E000:0x19E200]==y[0x19E000:0x19E200],'Native derived palette banks256..271 '+stem)
    for stem in ['event-call','event-return','loop-setup','final']:
        x=(d/(stem+'.ram')).read_bytes(); y=(reference/(stem+'.ram')).read_bytes(); lo,hi=0x19A218,0x19C000
        need(x[lo:hi]==y[lo:hi],'Exact gameplay state '+stem)
        gameplay.append({'boundary':stem,'bytes':hi-lo,'sha256':hashlib.sha256(x[lo:hi]).hexdigest(),'equal':True})
    p=(d/'background-entry.map-palette').read_bytes()
    for f in [d/'before-title.map-palette',d/'title-return.map-palette',d/'event-return.map-palette',d/'final.map-palette',*d.glob('video-*.map-palette')]:
        need(f.read_bytes()==p,'Map base512 palette preserved '+f.name)
    captures=[]
    for f in sorted(d.glob('continuous-*.pixels')):
        x,m=rgb(f.with_suffix('')); captures.append((m['frame'],bool(np.max(x)==0),float(x.mean()),int(np.count_nonzero(np.max(x,axis=2)))))
    before_fade=next(e['frame'] for e in es if e['kind']=='fade_patch_applied')
    short_window=[x for x in captures if before_fade<=x[0]<=timeline['title_return']+6]
    need(not any(x[1] for x in short_window),'No full-black captures during three short-fade window')
    # The independent long-black window is deliberately untouched, and exact
    # game pixels must still match before the first scoped patch.
    equal_pre=0
    for f in sorted(d.glob('continuous-*.pixels')):
        frame=int(f.stem.split('-')[1])
        if frame>=before_fade: break
        need(f.read_bytes()==(reference/f.name).read_bytes(),'Pre-patch pixels unchanged '+f.name); equal_pre+=1
    results={
        'passed':True,'scope':'One first-episode cold boot, temporary RAM instructions only, three short fades',
        'timeline':timeline,'matching_title_job_nodes':95,'matching_placement_count':25,
        'instruction_patch':{'unique_word_addresses':5,'word_address_bytes':20,'unique_changed_byte_addresses':10,'write_operations':44,'byte_write_operations':176,'changed_byte_operations':80,'per_call_restore':True,'calls_by_site':{hex(k):v for k,v in site_calls.items()},'pc_or_register_writes':0},
        'geometry_patch_bytes':6,'total_ram_byte_write_operations':182,
        'all_inputs_unchanged':True,'whole_exe_and_job_naturally_loaded':True,'original_words_at_all_ram_checkpoints':True,
        'gameplay_state_comparisons':gameplay,'source_map512_palette_preserved':True,'same_japanese_sprite_definitions':True,
        'native_derived_palette_banks256_through271_equal_before_title_and_event':True,
        'full_black_captures_in_short_fade_window':sum(x[1] for x in short_window),'short_fade_capture_interval':[short_window[0][0],short_window[-1][0]],
        'exact_unchanged_continuous_frames_before_patch':equal_pre,
        'frame_metrics':[{'frame':a,'full_black':b,'mean_rgb':c,'nonblack_pixels':d} for a,b,c,d in captures],
        'limits':['Only every second VSync was captured; no claim to detect a single unsampled black VSync.','No all-episode, skip/cancel/save/load, real-hardware, or permanent-media-patch validation.','Palette animation and later input timing may differ because the title interval is intentionally shorter.','Live audio capture is checked separately; subjective listening is not claimed.'],
    }
    out=Path(output) if output else d/'fade-validation.json';need(not out.exists(),'Fresh validation output');out.write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps({k:v for k,v in results.items() if k not in ['frame_metrics','timeline']},indent=2))
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run');p.add_argument('--output',type=Path);a=p.parse_args();run(a.run,a.output)
