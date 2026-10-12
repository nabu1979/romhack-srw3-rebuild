#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only audit of one native title candidate. Never builds or launches games.
Reuses a pinned independent disc parser/syndrome checker, never producer checks.
"""
import argparse,collections,hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'ui-integrated/opening-frames/private/build-01'
PRO=ROOT/'episode-title/native-map-overlay'
BUILD=PRO/'private/build-01'
RUN=PRO/'private/native-01'
OLD=ROOT/'episode-title/map-overlay-prototype/private/candidate-01'
EXE_BASE_SHA='5e971df4b44a5d6cf75644d0b0df42270dc79d3fa03c38c016c389526255cd84'
DISC_BASE_SHA='b6601c21660834f73426fae91face69429d24d188eae3be1e982686fabac1a4a'
JOB_BASE_SHA='cdd3edd8bf77dcc9f434c1ed4063081bfdf0a5b6ca928b1b4c288f1ff3fbd538'
SCE_SHA='64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5'
PATCH={5239:3,5240:2,5241:0,5244:1,615432:0,615433:0,615434:0,615435:0}
CHECKPOINTS=['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']

def need(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def obj(p):return json.loads(p.read_text())
def rows(p):return [json.loads(s)for s in p.read_bytes().splitlines()]
def load_module(name,p,h):
    need(digest(p)==h,'independent checker identity');s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def one(e,k,**match):
    x=[a for a in e if a['kind']==k and all(a.get(n)==v for n,v in match.items())]
    need(len(x)==1,'unique '+k+' '+str(match));return x[0]

def delta_gate(old,new,job_old,job_new):
    need(len(old)==len(new)==1230848,'EXE size')
    need({i:b for i,(a,b)in enumerate(zip(old,new))if a!=b}==PATCH,'exact EXE eight-byte delta')
    need(len(job_old)==len(job_new)==53889 and job_old[0x1ac5]==102 and job_new[0x1ac5]==180,'job delay/length')
    need([i for i,(a,b)in enumerate(zip(job_old,job_new))if a!=b]==[0x1ac5],'exact job one-byte delta')
    need(new[:2048]==old[:2048],'EXE header')

def static_audit():
    disc=load_module('independent_native_title_disc',ROOT/'frames/native-review/public/audit_disc.py','e9650509dc4fff02734cf246c8ec9b38c1d21ee76d47fa2a70deee941eee6db0')
    decoder=load_module('independent_native_title_maps',ROOT/'ui-review/title-frames/review_boundaries.py','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e')
    old=(BASE/'boot.exe').read_bytes();new=(BUILD/'boot.exe').read_bytes();job=(BUILD/'MAP_EFF.BIN').read_bytes();m=obj(BUILD/'build.json')
    need(sha(old)==EXE_BASE_SHA,'integrated EXE base identity')
    iso=disc.read_iso(BASE/'srw3.bin');need(iso==disc.read_iso(BUILD/'srw3.bin'),'ISO metadata and extents')
    iso_entries=iso['entries'];target=lambda p:next(x for x in iso_entries if x['path']==p)
    xe=target('SLPS_025.30;1');je=target('THIRD/MAP_EFF.BIN;1');se=target('THIRD/3_SCE.BIN;1')
    need((xe['lba'],xe['bytes'],je['lba'],je['bytes'])==(230042,len(old),232428,53889),'ISO target extents')
    with (BASE/'srw3.bin').open('rb')as f:
        need(disc.read_logical(f,xe['lba'],xe['bytes'])==old,'base whole embedded EXE')
        jobold=disc.read_logical(f,je['lba'],je['bytes']);sce=disc.read_logical(f,se['lba'],se['bytes'])
    need(sha(jobold)==JOB_BASE_SHA and sha(sce)==SCE_SHA,'base whole job/scenario identity')
    delta_gate(old,new,jobold,job)
    with (BUILD/'srw3.bin').open('rb')as f:
        for e,data in ((xe,new),(je,job),(se,sce)):need(disc.read_logical(f,e['lba'],e['bytes'])==data,'candidate embedded whole file')
    need((BUILD/'3_SCE.BIN').read_bytes()==(BASE/'3_SCE.BIN').read_bytes()==sce,'integrated scenario unchanged')
    need((BUILD/'srw3.cue').read_bytes()==(BASE/'srw3.cue').read_bytes(),'CUE unchanged')
    bm=obj(BASE/'build.json');need(new[892844:893260]==old[892844:893260] and sha(new[892844:893260])==bm['opening_callback_sha256'],'opening callback unchanged')
    for lo,hi in bm['owned_exe_spans']:need(new[lo:hi]==old[lo:hi],'integrated owned span preserved')
    original=(ROOT/'private/inputs/ps1-extracted/boot.exe').read_bytes()
    need(sha(original)=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','original EXE identity')
    at=lambda b,a,n:b[a-0x8000f800:a-0x8000f800+n]
    need(at(new,0x80038148,90112)==at(original,0x80037fa4,90112),'full font retained')
    for i in range(71):
        a=0x80036ea8+4*i;x=a+struct.unpack('<I',at(old,a,4))[0];y=a+struct.unpack('<I',at(new,a,4))[0]
        need(x==y and decoder.decode_lz(at(old,x+4,8192))[0]==decoder.decode_lz(at(new,y+4,8192))[0],'decoded UI map unchanged')
    expected={230044:(xe,old,new),230342:(xe,old,new),232431:(je,jobold,job)}
    for e in iso_entries:
        if e not in (xe,je):need(not any(e['lba']<=lba<e['lba']+e['sectors']for lba in expected),'other ISO extent touched')
    count=collections.Counter();hashes=[hashlib.sha256(),hashlib.sha256()];changed=[];samples=[]
    with (BASE/'srw3.bin').open('rb')as a,(BUILD/'srw3.bin').open('rb')as b:
        for lba in range(disc.TOTAL):
            x,y=a.read(2352),b.read(2352);need(len(x)==len(y)==2352,'raw disc size');hashes[0].update(x);hashes[1].update(y)
            if lba not in expected:need(x==y,'undeclared media sector')
            else:
                e,src,dst=expected[lba];errors,checks=disc.check_sector(lba,x,y,set(expected),e['lba'],src,dst)
                need(not errors and x!=y,'sector header/padding/EDC/ECC integrity');changed.append(lba);samples.append((lba,x,y,e['lba'],src,dst))
                for label,lo,hi in [('header',0,24),('payload',24,2072),('edc',2072,2076),('ecc_p',2076,2248),('ecc_q',2248,2352)]:count[label]+=sum(u!=v for u,v in zip(x[lo:hi],y[lo:hi]))
        need(a.read(1)==b.read(1)==b'','raw disc trailer')
    need(hashes[0].hexdigest()==DISC_BASE_SHA and count['header']==0 and count['payload']==9,'base/media delta')
    need(m['input_sha256']==m['after_sha256'] and m['inputs_unchanged'],'builder protected hashes')
    sourcepaths={'base_exe':BASE/'boot.exe','base_sce':BASE/'3_SCE.BIN','base_disc':BASE/'srw3.bin','base_cue':BASE/'srw3.cue','base_manifest':BASE/'build.json','original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','original_disc':ROOT/'private/inputs/disc/srw3.bin','map_eff':ROOT/'private/episode-title-render-assets/MAP_EFF.BIN','delay_evidence':ROOT/'episode-title/render-assets/native-delay-evidence.json','disc_helper':ROOT/'opening-telop/native-disc-patch/patch_disc.py','disc_reference':ROOT/'opening-telop/native-disc-patch/test_patch_disc.py','decoder':ROOT/'ui-review/title-frames/review_boundaries.py','builder':PRO/'public/build_native.py'}
    need({k:digest(p)for k,p in sourcepaths.items()}==m['input_sha256'],'current builder/protected input identities')
    need(sha(new)==m['output_exe_sha256'] and sha(job)==m['output_job_sha256'] and hashes[1].hexdigest()==m['disc_verification']['output_sha256'],'builder output identities')
    report={'base_disc_sha256':hashes[0].hexdigest(),'candidate_disc_sha256':hashes[1].hexdigest(),'candidate_exe_sha256':sha(new),'candidate_job_sha256':sha(job),'logical_payload_differences':9,'EXE_changed_bytes':8,'job_changed_bytes':1,'job_delay':[102,180],'changed_sectors':changed,'compared_sectors':disc.TOTAL,'byte_differences_by_region':dict(count),'EDC_ECC_syndrome_checks':6,'other_sectors_files_headers_padding_identical':True,'ISO_entries':len(iso_entries),'callback_bytes_preserved':416,'raw_font_bytes_preserved':90112,'decoded_UI_maps_preserved':71,'scenario_sha256':sha(sce),'protected_builder_inputs':m['input_sha256']}
    return report,{'disc':disc,'sector_samples':samples,'old_exe':old,'new_exe':new,'old_job':jobold,'new_job':job,'sce':sce}

def load_runtime():
    ctx={'run':obj(RUN/'run.json'),'events':rows(RUN/'events.jsonl'),'opening':rows(RUN/'opening/events.jsonl'),
         'old_opening':rows(ROOT/'ui-integrated/opening-frames/private/integrated-01/opening/events.jsonl'),
         'old_events':rows(OLD/'events.jsonl'),'sources':{},'ram':{},'metadata':{},'palettes':{},'pixel_hashes':{}}
    for key,filename in [('observer','observe_native.lua'),('entry_observer','observe_entry.lua'),('runner','run_native.py')]:ctx['sources'][key]=(PRO/'public'/filename).read_text()
    ctx['sources']['opening_observer']=(ROOT/'ui-integrated/opening-frames/public/observe_opening.lua').read_text()
    app=ROOT/'private/tools/redux/squashfs-root/AppRun';art=ROOT/'frames/asset-capacity/private/generated-normal'
    paths={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin','cue':BUILD/'srw3.cue','disc':BUILD/'srw3.bin','exe':BUILD/'boot.exe','job':BUILD/'MAP_EFF.BIN','sce':BUILD/'3_SCE.BIN','build':BUILD/'build.json','original_disc':ROOT/'private/inputs/disc/srw3.bin','original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','base_disc':BASE/'srw3.bin','card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd','atlas':art/'replace_bank7_atlas.decoded','observer':PRO/'public/observe_native.lua','entry_observer':PRO/'public/observe_entry.lua','opening_observer':ROOT/'ui-integrated/opening-frames/public/observe_opening.lua','runner':PRO/'public/run_native.py','opening_serializer':ROOT/'opening-telop/native-fastforward/run_probe.py','opening_contract':ROOT/'opening-telop/native-fastforward/contract.py','opening_hook':ROOT/'opening-telop/native-fastforward/build_hook.py','decoder':ROOT/'ui-review/title-frames/review_boundaries.py'}
    ctx['current_hashes']={k:digest(p)for k,p in paths.items()}
    ctx['private_card_hashes']={f'card{i}':digest(RUN/f'card{i}.mcd')for i in (1,2)}
    for n in CHECKPOINTS:ctx['ram'][n]=(RUN/(n+'.ram')).read_bytes()
    for p in RUN.glob('*.map-palette'):
        ctx['palettes'][p.stem]=p.read_bytes();ctx['metadata'][p.stem]=obj(p.with_suffix('.json'));ctx['pixel_hashes'][p.stem]=digest(p.with_suffix('.pixels'))
    ctx['loaded_exe']=(RUN/'loaded-exe.payload').read_bytes();ctx['loaded_opening_exe']=(RUN/'opening/loaded-exe.payload').read_bytes();ctx['loaded_job']=(RUN/'loaded-job.bin').read_bytes();ctx['loaded_scene']=(RUN/'opening/loaded-scene-block.bin').read_bytes()
    return ctx

def runtime_gate(c,static):
    r=c['run'];e=c['events'];oe=c['opening'];old=c['old_events'];src=c['sources']
    for k,v in {'returncode':0,'timed_out':False,'inputs_unchanged':True,'ram_injection':False,'pc_or_register_writes':0,'snapshot_restore':False,'external_executable':False,'emulator_launch_count':1,'frame_bound':18000}.items():need(r[k]==v,'native run contract '+k)
    need(r['input_sha256']==r['after_sha256']==c['current_hashes'],'runtime protected hashes')
    need(all(c['private_card_hashes'][k]==r['input_sha256'][k]for k in ('card1','card2')),'runtime private cards unchanged')
    for k,s in src.items():need(sha(s.encode())==r['input_sha256'][k],'executed source identity '+k)
    for k in ('observer','opening_observer'):
        s=src[k];need("ffi.cast('const uint8_t*'"in s and not any(x in s for x in ('writeU8','writeU16','writeU32','loadSaveState','loadExe')),'observer write/load API')
        need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',s),'observer CPU assignment')
    need(src['runner'].count('subprocess.Popen(')==1 and all(x in src['runner']for x in ("'-no-fastboot'","'-iso'","'-no-pcdrv'")),'natural single launch source')
    need('pad.clearOverride(B.CIRCLE);hit(\'first_map_loop_setup\''in src['observer'] and 'finished=true;pad.clearOverride(B.CIRCLE)'in src['observer'],'controller release source')
    for stream in (e,oe):
        need([x['seq']for x in stream]==list(range(1,len(stream)+1)) and not any(x['kind']=='observer_error'for x in stream),'ordered error-free events')
        need(stream[0]['cpu_pc']==0xbfc00000 and stream[0]['frame']==0,'observed BIOS reset')
    armed=one(e,'observer_armed');need(not armed['snapshot_restore'] and armed['ram_writes']==armed['pc_or_gpr_writes']==0,'cold native observer')
    need(c['loaded_exe']==c['loaded_opening_exe']==static['new_exe'][2048:],'natural whole EXE')
    need(c['loaded_job']==static['new_job'] and c['loaded_job'][0x1ac5]==180,'natural whole job')
    need(c['loaded_scene']==static['sce'][0x23bc:0x4e3c],'natural opening scene block')
    one(e,'native_exe_verified');jh=one(e,'title_job_handler');need(jh['whole_job_bytes']==53889 and jh['hold']==180,'natural job handler')
    complete=one(e,'complete');setup=one(e,'first_map_loop_setup');post=one(e,'post_setup_input_sample')
    need(e[-1]is complete and complete['reason']=='first map-loop setup plus one VSync' and complete['frame']==setup['frame']+1==post['frame'],'native stop boundary')
    need(complete['injected_write_bytes']==0 and complete['native_exe_verified'] and complete['native_job_verified'] and complete['host_circle_override_cleared'],'native terminal guards')
    need(setup['cpu_pc']==0x8008881c and setup['state']['vm_argument']==0x80010d03 and setup['state']['vm_opcode']==0x84,'first map setup contract')
    need(c['ram']['loop-setup'][0x10d02:0x10d04]==bytes([0x84,0]),'setup opcode argument')
    need(setup['host_circle_override_cleared'] and post['host_circle_override_cleared'],'host input released')
    fetch=lambda p:one(e,'selected_vm_fetch',fetch_pc=p)
    start=fetch(0x80010c87);ret=fetch(0x80010c8c);ev=fetch(0x80010cc8);evret=fetch(0x80010ccd);bg=fetch(0x80010c77)
    need(bg['opcode']==3 and bg['state']['overlay_enable0']==bg['state']['overlay_enable1']==0,'background skip/precondition')
    need(bg['seq']<start['seq']<jh['seq']<ret['seq']<ev['seq']<evret['seq']<setup['seq'],'native title event setup order')
    need(ev['opcode']==6 and evret['opcode']==0xd0 and evret['state']['vm_depth']==0,'opening event returned')
    need(len([x for x in e if x['kind']=='selected_vm_fetch' and x['fetch_pc']==0x8001710f and ev['seq']<x['seq']<evret['seq']])==1,'opening event helper')
    clear=one(e,'main_vm_fetch',fetch_pc=0x80010c92);need(ret['seq']<clear['seq']<ev['seq'] and c['ram']['event-call'][0x10c92:0x10c95]==bytes([0x80,2,0x3f]),'post-title clear retained')
    for n in ('event-call','event-return','loop-setup','final'):need(not any(c['ram'][n][0x157b23+i*0x12c]&1 for i in range(36)),'all36 overlays cleared')
    ld=one(e,'title_hold_loaded');lc=one(e,'title_hold_load_committed');hc=one(e,'title_hold_complete');decr=[x for x in e if x['kind']=='title_hold_decrement']
    need(ld['delay_operand']==180 and ld['counter_value']==lc['actual']==179 and ld['script_pc']==0x801c1ac5,'180 delay load')
    need(ld['object']==lc['object']==hc['object'] and hc['decrement_steps']==len(decr)==179,'180 delay counter object/count')
    need([x['ordinal']for x in decr]==list(range(1,180)) and [x['before']for x in decr]==list(range(179,0,-1)) and [x['after']for x in decr]==list(range(178,-1,-1)),'180 delay countdown sequence')
    need(all(x['object']==ld['object'] for x in decr) and hc['loaded_frame']==ld['frame'] and hc['elapsed_vsyncs']==hc['frame']-ld['frame']==180,'180 delay elapsed VSYNCs')
    need(ld['seq']<lc['seq']<decr[0]['seq']<decr[-1]['seq']<hc['seq'],'180 delay causal order')
    node=lambda p:one(e,'title_job_node',job_pc=p)
    s14=one(e,'signal_set',signal_argument=20);s15=one(e,'signal_set',signal_argument=21);s4=one(e,'signal_set',signal_argument=4,object=0x801c1b07);s0=one(e,'signal_set',signal_argument=0,object=0x801c1ada)
    chain=[hc,s14,s15,node(0x801c1aca),node(0x801c1add),s4,s0,node(0x801c1adc),ret]
    need(all(x['seq']<y['seq'] for x,y in zip(chain,chain[1:])),'native signal cleanup return')
    idle=one(e,'title_audio_wait_pass')['state'];need([idle[k]for k in ('queue_count','cd_pending','cd_state')]==[0,0,2],'shared audio idle predicate')
    one(e,'title_voice_handler');need(one(e,'title_voice_return')['return_value']==0x6001,'voice return6001')
    need(not any(x['kind']=='sound_enqueue' and x['command']==0x0d017001 for x in e),'title voice absent')
    def suffix_sound(stream):
        begin=one(stream,'main_vm_fetch',fetch_pc=0x80010c00)['seq']
        return [(x['command'],x['ra'])for x in stream if x['kind']=='sound_enqueue' and x['seq']>begin]
    need(suffix_sound(e)==suffix_sound(old),'other title/chapter audio sequence')
    oldret=one(old,'selected_vm_fetch',fetch_pc=0x80010c8c)
    bgm=lambda stream,lo:[(x['kind'],tuple(x['gpr'][k]for k in ('a0','a1','a2','a3')))for x in stream if x['kind']in ('bgm_sequence_play','bgm_sequence_volume')and x['seq']>lo]
    need(bgm(e,ret['seq'])==bgm(old,oldret['seq']) and len(bgm(e,ret['seq']))==2,'post-title BGM control arguments')
    jobs=lambda stream:[(x['job_pc'],x['opcode'],x['argument'])for x in stream if x['kind']=='title_job_node']
    need(jobs(e)==jobs(old) and len(jobs(e))==95,'title glyph job sequence')
    pre=[x for x in e if x['kind']in ('generated_placement','existing_placement')];commits=[x for x in e if x['kind']=='placement_committed'];oldpre=[x for x in old if x['kind']in ('generated_placement','existing_placement') and 'gpr'in x]
    need(collections.Counter(x['kind']for x in pre)=={'generated_placement':16,'existing_placement':9} and len(commits)==25,'native placement count')
    need(len({(x['kind'],x['slot'])for x in pre})==25,'native placement uniqueness')
    for x,y,z in zip(pre,commits,oldpre):
        need(y['placement_kind']==x['kind'] and x['cpu_pc']==(0x800c73ac if x['kind']=='generated_placement' else 0x800c61ec) and y['cpu_pc']==0x800a5c20 and y['seq']==x['seq']+1,'placement delay-slot/callee')
        need(all(x[k]==y[k]==z[k]for k in ('ordinal','slot','address','value')) and y['actual']==x['value'] and x['before']==z['before'],'placement identity/commit')
        need(x['state']['vm_argument']==z['state']['vm_argument'],'placement VM argument')
    ref=c['palettes']['before-title'];need(len(ref)==512,'map CLUT size')
    videos=sorted(n for n in c['metadata']if n.startswith('video-'));need(len(videos)>100,'dense title capture coverage')
    vf=[c['metadata'][n]['frame']for n in videos];need(vf[0]==start['frame'] and all(y-x==2 for x,y in zip(vf,vf[1:])),'title capture cadence')
    for n in CHECKPOINTS+videos:
        need(c['palettes'][n]==ref,'map CLUT0..15 retained')
        if n in ('before-title','title-return') or n.startswith('video-'):
            st=c['metadata'][n]['state'];need(st['map_flags']&1 and st['overlay_enable0']==st['overlay_enable1']==0,'map title overlay visibility')
    for n in CHECKPOINTS:
        raw=c['ram'][n];need(raw[0x19c000:0x19c200]==c['palettes'][n],'palette RAM correspondence')
        need(raw[0x38148:0x4e148]==static['new_exe'][0x28948:0x3e948],'resident full font')
    # Compare the callback interval exactly. Later frame-state samples are a
    # different authorized chapter-input schedule, not callback regressions.
    oldoe=c['old_opening'];need(len(oe)==len(oldoe),'opening event count preserved')
    diffs=collections.Counter();tail_frames=[];prefix_count=0
    tail_fields={'cpu_pc','cycles','vm_argument','vm_opcode','vm_depth','cd_state','cd_pending','pad_held','pad_pressed','sp'}
    for x,y in zip(oe,oldoe):
        if x['frame']<=8495 or x['kind']!='frame_state':
            need(x==y,'opening non-timing event difference in callback interval');prefix_count+=1
        else:
            keys={k for k in x.keys()|y.keys() if x.get(k)!=y.get(k)}
            need(keys<=tail_fields and x['kind']==y['kind'] and x['frame']==y['frame'],'unexpected post-opening tail change')
            diffs.update(keys)
            if keys:tail_frames.append(x['frame'])
    oc=one(oe,'complete');need(oc['voice_requests']==0 and oc['logical_steps']==2447 and oc['draw_calls']==2387,'opening runtime callback preservation')
    need(one(oe,'task15_registration',callback=0x800e97ac)['frame']==6077 and one(oe,'task15_registration',callback=0)['frame']==8495,'opening registration/cleanup timing')
    atl=[x for x in e if x['kind']=='native_atlas_verified'];maps=[x for x in e if x['kind']=='native_ui_map_verified'];need(len(atl)>=2 and maps and {4,5}<={x.get('template')for x in maps},'natural frame assets observed')
    need(post['pad_held']==0 and post['pad_pressed']==0,'post-setup game input sample')
    comparisons={}
    expected_pool_changes={0x1922d6+2*i for i in range(6)}
    for n in ('event-call','event-return','loop-setup','final'):
        new=c['ram'][n];reference=(OLD/(n+'.ram')).read_bytes()
        need(new[0x19a218:0x19c000]==reference[0x19a218:0x19c000],'unit/raw/state 7656-byte equality')
        actual={i for i in range(0x19141c,0x19c000)if new[i]!=reference[i]}
        need(actual==expected_pool_changes and all(new[i]==reference[i]+5 and new[i]==static['sce'][i-0x18f060] for i in actual),'larger pool existing scenario redirects only')
        before=obj(OLD/(n+'.json'))['state'];now=c['metadata'][n]['state'];need(all(now[k]==v for k,v in before.items()),'same semantic checkpoint state')
        comparisons[n]={'native_frame':c['metadata'][n]['frame'],'reference_frame':obj(OLD/(n+'.json'))['frame'],'identical_window_bytes':7656,'identical_window_sha256':sha(new[0x19a218:0x19c000]),'larger_pool_differences':6,'whole_RAM_differing_bytes':sum(x!=y for x,y in zip(new,reference))}
    visual=visual_gate(c)
    return {'natural_whole_EXE_bytes':len(c['loaded_exe']),'natural_whole_job_bytes':len(c['loaded_job']),'natural_scene_block_bytes':len(c['loaded_scene']),
      'BIOS_reset_observed':True,'recorded_cold_boot_launches':1,'auditor_new_game_runs':0,'injected_bytes':0,
      'hold':{'operand':180,'stored_counter':179,'decrements':179,'elapsed_vsyncs':180,'load_frame':ld['frame'],'resume_frame':hc['frame']},
      'frames':{'title_entry':start['frame'],'signal14':s14['frame'],'signal15':s15['frame'],'root_cleanup':node(0x801c1aca)['frame'],'child_cleanup':node(0x801c1add)['frame'],'title_return':ret['frame'],'event_call':ev['frame'],'event_return':evret['frame'],'first_setup':setup['frame'],'stop':complete['frame']},
      'title_voice_commands':0,'matching_other_audio_commands':len(suffix_sound(e)),'glyph_job_nodes':95,'generated_placements':16,'existing_placements':9,'verified_callee_commits':25,
      'map_palette_sha256':sha(ref),'dense_title_samples':len(videos),'capture_interval_vsyncs':2,
      'opening':{'events':len(oe),'compared_to_previous_integrated_run':True,'callback_interval_and_other_events_exactly_equal':prefix_count,'post_cleanup_tail_field_differences':dict(diffs),'tail_difference_frame_range':[min(tail_frames),max(tail_frames)],'callbacks':2387,'logical_updates':2447},
      'frame_asset_runtime':{'atlas_loads':len(atl),'UI_map_decodes':len(maps),'unique_map_records':len({x['record']for x in maps})},
      'post_setup_input':{'pad_pressed':post['pad_pressed'],'pad_held':post['pad_held'],'host_circle_override_cleared':True},
      'state_comparisons':comparisons,'identical_state_window':['0x8019a218','0x8019c000'],'larger_pool_scope':['0x8019141c','0x8019c000'],'larger_pool_excluded_scenario_redirect_addresses':[hex(0x80000000+i)for i in sorted(expected_pool_changes)],'visual':visual,
      'events_sha256':digest(RUN/'events.jsonl'),'opening_events_sha256':digest(RUN/'opening/events.jsonl'),'run_sha256':digest(RUN/'run.json')}

def visual_gate(c):
    # Exclude only the observed moving ship. All title pixels remain included.
    def masked(raw):
        need(len(raw)==320*232*2,'visual raw pixel dimensions')
        return b''.join(raw[y*640:(y*320+(30 if 95<=y<195 else 320))*2]+(raw[(y*320+110)*2:(y+1)*640]if 95<=y<195 else b'')for y in range(232))
    ref=masked((RUN/'title-0300.pixels').read_bytes());same=[]
    for n in sorted(k for k in c['metadata']if k.startswith('video-')):
        m=c['metadata'][n];need((m['width'],m['height'],m['bpp'])==(320,232,0),'visual metadata dimensions')
        if masked((RUN/(n+'.pixels')).read_bytes())==ref:same.append(m['frame'])
    need(same and all(y-x==2 for x,y in zip(same,same[1:])),'contiguous clear-title sampled plateau')
    return {'reference':'title-0300','excluded_animated_ship_rectangle_xyxy':[30,95,110,195],
      'all_other_pixels_reference_sha256':sha(ref),'matching_dense_samples':len(same),'first_frame':same[0],'last_frame':same[-1],'sampled_span_vsyncs':same[-1]-same[0],
      'manual_views':['title+240','title+300','title+330','title+360','frames10359/10361/10493/10495'],
      'interpretation':'67 samples at two-VSync intervals match the clear-title reference outside the declared ship rectangle. First/last unsampled exact legibility boundaries and real-hardware seconds are not proven; this is not a claim of identical F readable duration.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(not a.output.exists(),'output must be new');need(a.output.resolve().parent in [ROOT/'episode-title/native-map-overlay-review/public',ROOT/'episode-title/native-map-overlay-review/private'],'review output only')
    s,d=static_audit();r=runtime_gate(load_runtime(),d)
    out={'schema':1,'result':'PASS one frozen native first-episode cold boot; no wider compatibility claim','static':s,'runtime':r,
      'limits':['No new emulator execution by auditor; one producer cold boot only.','No CPU fixture, all-scenario, cancel/skip/save-load, real-hardware, or unique hardware input-enable claim.','84/00 is first-map setup; host override release and game input samples are recorded separately.','Audio command and BGM control verification only; preview has no audio.','180 is the F delay operand, measured in the Third consumer; not equal full-title readable duration.','Whole RAM is not equal; 7656-byte state window equality and six known SCE redirects in the larger window are separately reported.']}
    a.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(out['result'])
if __name__=='__main__':main()
