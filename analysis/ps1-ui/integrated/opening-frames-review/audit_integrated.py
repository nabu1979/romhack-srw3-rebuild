#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded offline integration audit. Reuse frozen independent read-only gates.
No game launch, installation, asset write, media construction, or producer write.
Only aggregate numbers and hashes are emitted. Checks survive python -O.
"""
import argparse, collections, copy, hashlib, importlib.util, json, re, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
PUB = ROOT/'ui-integrated/opening-frames/public'
PRI = PUB.parent/'private'
RUN = PRI/'integrated-01'
BASE = ROOT/'frames/runtime-prototype/private/baseline-02'
FRAME = ROOT/'frames/native-prototype/private/native-01'
RAM = ROOT/'frames/runtime-prototype/private/candidate-02'

def need(ok, why):
    if not ok: raise ValueError(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def obj(p): return json.loads(p.read_text())
def events(p): return [json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
def load(name, path, checksum):
    need(digest(path)==checksum, 'Frozen independent checker '+name)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
NATIVE_PATH=ROOT/'frames/native-review/public/audit_native.py'
DISC_PATH=ROOT/'frames/native-review/public/audit_disc.py'
native=load('independent_frame_gate',NATIVE_PATH,'1771604cf45362159040686597aaeab41f80769f13df9410cb22b0c6c6c607a0')
disc=load('independent_disc_gate',DISC_PATH,'e9650509dc4fff02734cf246c8ec9b38c1d21ee76d47fa2a70deee941eee6db0')

def merge_gate(old, opening, frame, combined):
    need(len(old)==len(opening)==len(frame)==len(combined),'Component length')
    a={i for i,(x,y) in enumerate(zip(old,opening)) if x!=y}
    b={i for i,(x,y) in enumerate(zip(old,frame)) if x!=y}
    need(a and b and not a&b,'Disjoint nonempty component edits')
    need(all(combined[i]==(opening[i] if i in a else frame[i] if i in b else old[i]) for i in range(len(old))),'Wrong component or unauthorized merge byte')
    return a,b

def static_gate():
    old=(ROOT/'private/inputs/ps1-extracted/boot.exe').read_bytes()
    opening=(ROOT/'opening-telop/native-fastforward/private/candidate-copy-v3/boot.exe').read_bytes()
    frame=(ROOT/'frames/native-prototype/private/build-01/boot.exe').read_bytes()
    combined=(PRI/'build-01/boot.exe').read_bytes()
    need(sha(opening)=='0fa3f38378764051d11dc105381bda3ad2836ee1e7699693a14262d65ecf2c30','Opening component identity')
    need(sha(frame)=='b47a154ec02b8098fee1c12a8982e4f25ebfe7d4b0344168c55e97504dcb07c4','Frame component identity')
    a,b=merge_gate(old,opening,frame,combined);need((len(a),len(b))==(323,69682),'Component change counts')
    om=obj(ROOT/'opening-telop/native-disc-patch/disc-copy-v3-manifest.json')
    fm=obj(ROOT/'frames/native-prototype/private/build-01/build.json')
    os=om['candidate_contract']['SLPS_025.30']['allowed_spans'];fs=fm['owned_exe_spans']
    need(not any(max(x,u)<min(y,v) for x,y in os for u,v in fs),'Owner overlap')
    need(all(any(x<=i<y for x,y in os) for i in a) and all(any(x<=i<y for x,y in fs) for i in b),'Component owner escape')
    need(combined[892844:893260]==opening[892844:893260] and len(combined[892844:893260])==416,'Callback component equality')
    # The opening delta is outside frame-owned spans. Remove it only in memory
    # to reuse the existing independent full frame-layout proof unchanged.
    restored=bytearray(combined)
    for i in a: restored[i]=old[i]
    recipe=obj(ROOT/'frames/repack-assessment/public/relocation_recipe.json')
    st,assets,reloc=native.static_gate(old,bytes(restored),(ROOT/'private/f-ui-reference/extracted/boot.exe').read_bytes(),recipe)
    need(bytes(restored)==frame,'Recovered exact frame component')
    need(native.read(combined,0x80038148,90112)==native.read(old,0x80037fa4,90112),'Actual combined rawfont')
    for i in range(71):
        p=0x80036ea8+4*i;t=p+native.u32(combined,p)
        need(native.decode(combined,t+4)[0]==native.decode(frame,t+4)[0],'Actual combined map '+str(i))
    oldsc=(ROOT/'private/inputs/ps1-extracted/3_SCE.BIN').read_bytes();sc=(PRI/'build-01/3_SCE.BIN').read_bytes()
    need(sc==(ROOT/'opening-telop/native-fastforward/private/candidate-copy-v3/3_SCE.BIN').read_bytes(),'Scenario component')
    need(len(sc)==len(oldsc) and [i for i,(x,y) in enumerate(zip(oldsc,sc)) if x!=y]==list(range(12918,12930,2)),'Exactly six scenario bytes')
    need(all(sc[i]==oldsc[i]+5 for i in range(12918,12930,2)),'Scenario redirect values')
    return {'opening_changed_bytes':len(a),'frames_changed_bytes':len(b),'combined_changed_bytes':len(a|b),'changed_byte_conflicts':0,'owned_span_conflicts':0,'all_components_byte_exact':True,'callback_bytes':416,'scenario_changed_bytes':6,'font_bytes_equal':90112,'non_target_maps_equal':70,'combined_exe_sha256':sha(combined),'combined_sce_sha256':sha(sc),'font_address_relocation':{'original':'0x80037fa4','combined':'0x80038148','pointer':'0x80038144'},'map_relocations':{str(i):[hex(0x80036ea8+4*i+native.u32(old,0x80036ea8+4*i)),hex(0x80036ea8+4*i+native.u32(combined,0x80036ea8+4*i))] for i in range(71)}},(old,opening,frame,combined,oldsc,sc,assets)

def disc_gate(data):
    old,opening,frame,new,oldsc,sc,assets=data
    op=ROOT/'private/inputs/disc/srw3.bin';np=PRI/'build-01/srw3.bin'
    cue=(ROOT/'private/inputs/disc/srw3.cue').read_bytes();need(cue==(PRI/'build-01/srw3.cue').read_bytes(),'CUE identity')
    tracks,pregap,audio=disc.parse_cue(cue.decode('ascii'))
    iso=disc.read_iso(op);need(iso==disc.read_iso(np),'Full ISO metadata/extent equality')
    expected={};entries=[]
    for name,a,b in [('SLPS_025.30;1',old,new),('THIRD/3_SCE.BIN;1',oldsc,sc)]:
        es=[x for x in iso['entries'] if x['path']==name];need(len(es)==1,'Unique ISO target');e=es[0];entries.append(e)
        need(e['bytes']==len(a)==len(b),'Target size')
        with op.open('rb') as f: need(disc.read_logical(f,e['lba'],e['bytes'])==a,'Original whole embedded file')
        with np.open('rb') as f: need(disc.read_logical(f,e['lba'],e['bytes'])==b,'Integrated whole embedded file')
        for off in range(0,len(a),2048):
            if a[off:off+2048]!=b[off:off+2048]:
                lba=e['lba']+off//2048;need(lba not in expected,'Target sector collision');expected[lba]=(e,a,b)
    need(len(expected)==52 and max(expected)<pregap,'Expected 52 data sectors')
    for e in iso['entries']:
        if e not in entries: need(not any(e['lba']<=x<e['lba']+e['sectors'] for x in expected),'Other ISO extent touched')
    counts=collections.Counter();changed=[];hashes=[hashlib.sha256(),hashlib.sha256()];audiohash=hashlib.sha256();sample=None
    with op.open('rb') as a,np.open('rb') as b:
        for lba in range(disc.TOTAL):
            x,y=a.read(2352),b.read(2352);need(len(x)==len(y)==2352,'Disc length');hashes[0].update(x);hashes[1].update(y)
            if lba not in expected: need(x==y,'Outside allowed sector')
            else:
                e,ob,nb=expected[lba];errors,checks=disc.check_sector(lba,x,y,set(expected),e['lba'],ob,nb)
                need(not errors and x!=y,'Sector integrity '+str(lba));changed.append(lba)
                for label,start,end in [('header',0,24),('payload',24,2072),('edc',2072,2076),('ecc_p',2076,2248),('ecc_q',2248,2352)]: counts[label]+=sum(u!=v for u,v in zip(x[start:end],y[start:end]))
                if sample is None: sample=(lba,x,y,e,ob,nb)
            if lba>=pregap: need(x==y,'Audio or pregap differs');audiohash.update(x)
        need(a.read(1)==b.read(1)==b'','No trailing disc bytes')
    need(counts['header']==0 and counts['payload']==70011 and set(changed)==set(expected),'Full media delta')
    return {'compared_sectors':disc.TOTAL,'changed_sector_count':len(changed),'changed_sectors':changed,'changed_bytes_by_region':dict(counts),'original_and_candidate_integrity_checks':104,'edc_ecc_p_q_valid':True,'headers_subheaders_padding_unchanged':True,'other_iso_files_unchanged':True,'audio_pregap_unchanged':True,'audio_pregap_sha256':audiohash.hexdigest(),'source_sha256':hashes[0].hexdigest(),'candidate_sha256':hashes[1].hexdigest()},sample

def opening_gate(data,ne):
    ev=events(RUN/'opening');nr=obj(RUN/'run.json');new,sc=data[3],data[5]
    for v in (ev,ne): need([x['seq'] for x in v]==list(range(1,len(v)+1)) and not any(x['kind']=='observer_error' for x in v),'Ordered error-free event stream')
    need(ev[0]['cpu_pc']==ne[0]['pc']==0xbfc00000,'Observed BIOS reset')
    for key,value in {'returncode':0,'timed_out':False,'inputs_unchanged':True,'emulator_launch_count':1,'ram_injection':False,'pc_or_register_writes':0,'snapshot_restore':False,'external_executable':False}.items(): need(nr[key]==value,'Run contract '+key)
    for key,name in [('observer','observe_frames.lua'),('opening_observer','observe_opening.lua'),('entry_observer','observe_integrated.lua'),('runner','run_integrated.py')]: need(nr['input_sha256'][key]==digest(PUB/name),'Executed source '+key)
    sources=[(PUB/n).read_text() for n in ('observe_frames.lua','observe_opening.lua')]
    for source in sources:
        need("ffi.cast('const uint8_t*'" in source and not any(t in source for t in ('writeU8','writeU16','writeU32','loadState','loadExe')),'Observer mutator API')
        need(not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',source),'CPU assignment')
    runner=(PUB/'run_integrated.py').read_text();need(all(t in runner for t in ("'-no-fastboot'","'-iso'","'-exec'","'-2mb'")) and runner.count('subprocess.Popen(')==1,'Single disc cold-boot launcher')
    need((RUN/'loaded-exe.payload').read_bytes()==(RUN/'opening/loaded-exe.payload').read_bytes()==new[2048:],'Natural whole EXE')
    need((RUN/'opening/loaded-scene-block.bin').read_bytes()==sc[0x23bc:0x4e3c],'Natural whole scenario block')
    select=lambda k:[x for x in ev if x['kind']==k]
    def one(k,p=lambda e:True):
        rows=[x for x in select(k) if p(x)];need(len(rows)==1,'Unique opening '+k);return rows[0]
    load_event=one('executable_load_observed');verified=one('boot_image_verified');entry=one('opening_entry');reg=one('task15_registration',lambda e:e['callback']==0x800e97ac);clear=one('task15_registration',lambda e:e['callback']==0)
    need(load_event['seq']<verified['seq']<=entry['seq']<reg['seq']<clear['seq'],'Natural startup causal order')
    need((entry['frame'],reg['frame'],clear['frame'])==(5670,6077,8495),'Measured boundaries')
    vm=[x for x in ne if x['kind']=='vm_fetch' and x['fetch']==0x80192319];need(len(vm)==1 and vm[0]['frame']==8496,'Immediate next VM')
    steps=select('logical_step');draw=select('renderer_call');en=select('native_entry');ret=select('native_return');up=select('native_update_entry');groups=collections.defaultdict(list);updates=collections.defaultdict(list)
    need(len(en)==len(ret)==len(draw)==2387 and len(steps)==len(up)==2447,'Native callback/update coverage')
    need([x['logical'] for x in steps]==list(range(1,2448)) and [x['tick'] for x in draw]==list(range(1,2388)),'Contiguous callbacks/logical ordinals')
    for x in steps:
        expected=x['inner']==1 and bool(x['pad_held']&8) and x['signal']==0 and not x['skip_active'] and not (x['pad_held']|x['pad_pressed'])&0x820
        need(x['extra_update'] is expected,'Independent R1/START policy');groups[x['tick']].append(x)
        need(x['bgm']=={'bank':51,'left':88,'right':88,'sequence':0,'soundbank':1,'state':129},'BGM controls')
    for x in up: updates[x['tick']].append(x)
    for a,b,d in zip(en,ret,draw):
        t=a['tick'];ss=groups[t];uu=updates[t]
        need(a['preserved']==b['preserved'] and a['preserved']['gp']==0x8013bcf0,'Callee-save preservation')
        need(t==b['tick']==d['tick'] and d['logical']==ss[-1]['logical'],'Renderer endpoint')
        need([x['inner'] for x in ss]==list(range(1,len(ss)+1)) and 1<=len(ss)<=2 and len(uu)==len(ss)==b['update_entries'],'Reentry bound')
        need(ss[0]['extra_update']==(len(ss)==2) and not ss[-1]['extra_update'],'Native actual reentry')
        need([x['used'] for x in uu]==([16] if len(uu)==1 else [16,0xffffffff]),'Actual update tokens')
        need(all(x['sp']==a['preserved']['sp']-32 and x['saved_ra']==a['preserved']['ra'] and x['saved_s2']==a['preserved']['s2'] for x in uu),'Actual stack frame')
    hit=one('input_match');need(hit['frame']==8430 and hit['pad_held']&0x808==0x808,'R1 plus START')
    need(any(x['extra_update'] for x in steps if 6202<=x['frame']<6260),'Held acceleration')
    need(not any(x['extra_update'] for x in steps if 6262<=x['frame']<8400 or x['seq']>hit['seq']),'Release normal and START priority')
    chain=[hit,one('signal_write',lambda e:e['signal']==7),one('signal_read',lambda e:e['signal']==7),one('voice_stop_handler'),one('sound_enqueue',lambda e:e['command']==0x0e000000),clear,one('post_task15_registration',lambda e:e['callback']==0x800e6080)]
    need(all(a['seq']<b['seq'] for a,b in zip(chain,chain[1:])),'Single cleanup chain')
    need(not select('voice_handler') and not any(x['command']>>24==13 for x in select('sound_enqueue')) and ev[-1]['voice_requests']==0,'No narration control event')
    need(sum(x['extra_update'] for x in steps)==60,'Extra update count')
    return {'observed_bios_reset':True,'recorded_cold_boot_launches':1,'reviewer_new_runs':0,'natural_whole_exe_bytes':len(new)-2048,'natural_whole_scenario_block_bytes':0x2a80,'entry':5670,'callback_start':6077,'callbacks':2387,'logical_updates':2447,'extra_updates':60,'R1_hold_release_and_START_priority':True,'callee_save_stack_and_one_renderer_per_callback':True,'cleanup':8495,'next_VM':8496,'narration_control_requests':0,'acoustic_waveform_verified':False,'BGM_control_unchanged':True}

def event_gate(ne):
    a=[copy.deepcopy(x) for x in events(FRAME) if x['frame']>=8496];b=[copy.deepcopy(x) for x in ne if x['frame']>=8496]
    need(len(a)==len(b)==11109,'Suffix event count');pc=[];key='LoadImage:0:480:256:32:80068e6c'
    ta=a[-1].pop('transfer_counts');tb=b[-1].pop('transfer_counts')
    need({k:(ta.get(k),tb.get(k)) for k in ta.keys()|tb.keys() if ta.get(k)!=tb.get(k)}=={key:(8027,7999)},'Bounded cumulative CLUT difference')
    suffix=lambda rows:sum(x['kind']=='gpu_transfer' and x['api']=='LoadImage' and (x['x'],x['y'],x['w'],x['h'],x['ra'])==(0,480,256,32,0x80068e6c) for x in rows)
    need(suffix(a)==suffix(b)==1560,'Suffix CLUT transfers')
    for x,y in zip(a,b):
        x.pop('seq');y.pop('seq')
        if x.get('pc')!=y.get('pc'):
            need(x['kind']==y['kind'] and x['kind'] in native.ASYNC,'Synchronous PC difference')
            pc.append({'frame':x['frame'],'kind':x['kind'],'frame_native_pc':hex(x['pc']),'integrated_pc':hex(y['pc'])})
        if x['kind'] in native.ASYNC: x.pop('pc');y.pop('pc')
        need(x==y,'Unexpected non-PC suffix event difference')
    need(len(pc)==645,'PC difference cardinality')
    kinds=dict(collections.Counter(x['kind'] for x in pc));need(kinds=={'controller':7,'state_change':636,'map_change':1,'progress':1},'PC difference kinds')
    return {'suffix_events':len(a),'all_nonexcluded_fields_equal':True,'asynchronous_PC_differences':len(pc),'PC_difference_kinds':kinds,'PC_addresses':sorted({x[k] for x in pc for k in ('frame_native_pc','integrated_pc')}),'controller_PC_samples':[x for x in pc if x['kind']=='controller'],'instruction_lockstep_claimed':False,'cumulative_CLUT_counts':[8027,7999],'suffix_CLUT_counts':[1560,1560],'prefix_CLUT_counts':[6467,6439],'prefix_delta':-28,'exact_cause_of_prefix_delta_isolated':False}

def captures_gate(data,ne):
    old,opening,frame,new,oldsc,sc,assets=data;expected=native.border(assets[2],assets[3]);need(len(expected)==5882,'F border oracle')
    names={p.stem for p in BASE.glob('capture-*.json')}|{'initial','final'}
    need(len(names)==119 and names=={p.stem for p in RUN.glob('capture-*.json')}|{'initial','final'},'Exact complete capture set')
    totals=collections.Counter();pre=[];buffer=[];posthash=[];fixture=None
    for name in sorted(names):
        m=obj(RUN/(name+'.json'));bm=obj(BASE/(name+'.json'));nm=obj(FRAME/(name+'.json'));p=(RUN/(name+'.pixels')).read_bytes();ref=(FRAME/(name+'.pixels')).read_bytes();active=m['state']['layers'];f=(RUN/(name+'.font')).read_bytes();bf=(BASE/(name+'.font')).read_bytes()
        need(len(f)==len(bf)==8192,'Raster shape');totals['raster_nonzero' if any(f) else 'raster_zero']+=1
        if f!=bf:
            need(not any(active[str(i)]['active'] for i in (0,1)),'Active raster difference')
            buffer.append({'frame':m['frame'],'bytes':sum(x!=y for x,y in zip(f,bf)),'whole_screen_equal':p==ref,'original_sha256':sha(bf),'integrated_sha256':sha(f),'pointer':hex(m['state']['raster'])})
        if m['frame']<8496:
            need(not any(active[str(i)]['active'] for i in (0,1)),'Active frame outside scope')
            pre.append({'name':name,'frame':m['frame'],'different_pixels':sum(x!=y for x,y in zip(struct.unpack('<74240H',p),struct.unpack('<74240H',ref)))});continue
        need(m==nm and p==ref==(RAM/(name+'.pixels')).read_bytes(),'Whole suffix capture')
        b=(BASE/(name+'.pixels')).read_bytes();bp=(BASE/(name+'.palette')).read_bytes();np=(RUN/(name+'.palette')).read_bytes()
        totals.update(native.capture_gate(b,p,m,bp,np,expected));totals['post_captures']+=1
        for i in (0,1): totals['active_'+str(i)]+=active[str(i)]['active']
        bu=(BASE/(name+'.ui')).read_bytes();nu=(RUN/(name+'.ui')).read_bytes();need(len(bu)==len(nu)==8448,'UI size')
        for l in (0,1):
            for db in (0,1):
                o=l*0xed4+0x5ec+db*20;need(bu[o+4:o+20]==nu[o+4:o+20],'Face geometry')
        if all(active[str(i)]['active'] for i in (0,1)) and fixture is None: fixture=(b,p,m,bp,np,expected)
        posthash.append({'name':name,'frame':m['frame'],'sha256':sha(p)})
    need([(x['frame'],x['bytes'],x['whole_screen_equal']) for x in buffer]==[(8535,8156,True)],'Only one disclosed inactive raster difference')
    need((totals['post_captures'],totals['borders'],totals['border_pixels'],totals['face_pixels'],totals['text_color_pixels'])==(111,182,1070524,291200,182005),'All active coverage')
    need(len(pre)==8 and sum(x['different_pixels']!=0 for x in pre)==6,'Separate opening-time captures')
    for name in ('initial','final'):
        memory=(RUN/(name+'.ram')).read_bytes();need(memory[0x38148:0x4e148]==native.read(old,0x80037fa4,90112),'Resident original full font')
    pp=[[x for x in native.primitives((d/'primitives.bin').read_bytes()) if x[0]>=8496] for d in (RUN,FRAME,RAM,BASE)]
    need(pp[0]==pp[1]==pp[2] and len(pp[0])==len(pp[3])==34380,'Every suffix primitive')
    same=changed=font=0
    for a,b in zip(pp[3],pp[0]):
        need(a[:3]==b[:3] and len(a[3])==len(b[3]),'Primitive location/timing')
        if a[3]==b[3]: same+=1
        else: need(a[1]==0x800715d4 and a[3][:8]==b[3][:8] and a[3][12:]==b[3][12:] and struct.unpack_from('<H',b[3],10)[0]==0x7a47,'Only frame UV/CLUT');changed+=1
        if len(a[3])>=12 and a[3][3]&252 in (0x64,0x74,0x7c) and struct.unpack_from('<H',a[3],10)[0]==0x7a43: need(a==b,'Original bank3 text sprite');font+=1
    need((same,changed,font)==(24140,10240,5348),'Original/text primitive coverage')
    end=ne[-1];need(end['closed']==10202 and end['frame']==10322 and end['kind']=='complete' and end['map_copies']==16 and end['portrait_calls']==10 and end['conflicts']==end['write_bytes']==0,'Close+120 and ownership')
    need(all(not any(x['state']['layers'][str(i)]['active'] for i in (0,1)) for x in ne if x['frame']>=10202 and 'state'in x),'No reopen during tail')
    need(not any(x['down'] for x in ne if x['kind']=='controller' and x['frame']>=10202),'No pressed input after close')
    ca,cm=assets[4:]
    for i in (1,2): need((RUN/f'atlas-natural-{i}.bin').read_bytes()==ca,'Natural atlas')
    for f in (1672,5668): need((RUN/f'atlas-upload-{f}.bin').read_bytes()==native.upload(ca),'Actual atlas upload')
    mapload=[x for x in ne if x['kind']=='native_map_verified'];need(len(mapload)==16 and all(x['record']==0x8004e148 and x['bytes']==656 for x in mapload),'Native target map decode')
    return {'capture_pairs':119,**dict(totals),'suffix_fullscreen_pixels_compared_per_reference':111*74240,'hard_gate_pixel_differences':0,'preboundary_separate_scope':pre,'inactive_raster_differences':buffer,'raster_equal_samples':118,'rawfont_bytes_equal':90112,'unchanged_bank3_text_sprites':font,'suffix_primitives':34380,'original_identical_primitives':same,'frame_UV_CLUT_only':changed,'close':10202,'final':10322,'atlas_decodes':2,'atlas_uploads':2,'target_map_decodes':16,'suffix_capture_hashes':posthash},fixture

def negative_controls(data,fixture,sample):
    out={}
    def reject(name,cb):
        try: cb()
        except (ValueError,disc.AuditFailure): out[name]='rejected'
        else: raise ValueError('Negative escaped '+name)
    old,opening,frame,combined=data[:4]
    bad=bytearray(combined);bad[2048]^=1;reject('unauthorized_merge_byte',lambda:merge_gate(old,opening,frame,bad))
    reject('missing_opening_component',lambda:merge_gate(old,opening,frame,frame))
    reject('wrong_frame_component',lambda:merge_gate(old,opening,frame,opening))
    b,p,m,bp,np,expected=fixture;x,y,c=expected[-1];bad=bytearray(p);bad[((152+y)*320+x)*2]^=1
    reject('one_F_border_pixel',lambda:native.capture_gate(b,bad,m,bp,np,expected))
    bad=bytearray(p);bad[(164*320+8)*2]^=1;reject('one_portrait_pixel',lambda:native.capture_gate(b,bad,m,bp,np,expected))
    colors={v&32767 for v in struct.unpack_from('<16H',bp,0x1260) if v&32767};words=struct.unpack('<74240H',b);i=next(y*320+x for y in range(16,64) for x in range(48,312) if words[y*320+x]&32767 in colors)
    bad=bytearray(p);bad[i*2]^=1;reject('one_text_color_pixel',lambda:native.capture_gate(b,bad,m,bp,np,expected))
    lba,x,y,e,ob,nb=sample;bad=bytearray(y);bad[2076]^=1;errors,_=disc.check_sector(lba,x,bad,{lba},e['lba'],ob,nb);need('candidate_ecc_p_mismatch' in errors,'ECC negative');out['one_ECC_P_byte']='rejected'
    return out

def protected_files():
    dirs=[PUB,PRI/'build-01',RUN,BASE,FRAME,RAM,ROOT/'opening-telop/native-fastforward/private/candidate-copy-v3',ROOT/'opening-telop/native-fastforward/private/native-cold-boot-v1']
    ps={p for d in dirs for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    ps.update([ROOT/'private/inputs/disc/srw3.bin',ROOT/'private/inputs/disc/srw3.cue',ROOT/'private/inputs/ps1-extracted/boot.exe',ROOT/'private/inputs/ps1-extracted/3_SCE.BIN',ROOT/'private/f-ui-reference/extracted/boot.exe',NATIVE_PATH,DISC_PATH,ROOT/'frames/native-prototype/private/build-01/boot.exe',ROOT/'frames/native-prototype/private/build-01/build.json',ROOT/'frames/repack-assessment/public/relocation_recipe.json',ROOT/'opening-telop/native-disc-patch/disc-copy-v3-manifest.json'])
    return sorted(ps)

def audit():
    paths=protected_files();before={str(p.relative_to(ROOT)):digest(p) for p in paths}
    sums=obj(PUB/'SHA256SUMS.json');need(set(sums)|{'SHA256SUMS.json'}=={p.name for p in PUB.iterdir() if p.is_file()},'Frozen public file list')
    for n,h in sums.items(): need(digest(PUB/n)==h,'Frozen public hash '+n)
    static,data=static_gate();media,sample=disc_gate(data);ne=events(RUN);opening=opening_gate(data,ne);ev=event_gate(ne);capture,fixture=captures_gate(data,ne);negative=negative_controls(data,fixture,sample)
    after={str(p.relative_to(ROOT)):digest(p) for p in paths};need(before==after and paths==protected_files(),'Input file/hash stability')
    return {'result':'PASS_WITH_BOUNDED_LIMITS','new_game_runs':0,'producer_reports_used_as_pass_oracle':False,'reused_independent_sources':{str(p.relative_to(ROOT)):digest(p) for p in (NATIVE_PATH,DISC_PATH)},'components':static,'disc':media,'opening':opening,'suffix_events':ev,'captures':capture,'negative_controls':negative,'input_integrity':{'protected_files':len(paths),'unchanged':True,'manifest_sha256':sha(json.dumps(before,sort_keys=True).encode()),'producer_public_hashes':sums},'limits':['One saved integrated cold boot; no all-scene, all-feature, hardware, or acoustic guarantee.','Opening-time 8 captures are separate; 6 differ. No all-state-equivalence claim.','Inactive f8535 raster differs by 8156/8192 bytes; full screen identical, precise cause not isolated.','Cumulative CLUT transfers differ by -28 before the causal boundary; exact cause not isolated.','Asynchronous PC samples and explicit font/map address relocations are reported, not instruction lockstep.','Text evidence combines original rawfont, 5348 text sprites, and actual bidirectional bank3-color pixels; zero raster equality alone is insufficient.','Original hook paths are bounded observations, not an exhaustive GPU-writer investigation.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=audit()
    review=Path(__file__).resolve().parents[1];need(review in a.output.resolve().parents and not a.output.exists(),'Fresh reviewer-owned output')
    with a.output.open('x') as f: json.dump(r,f,indent=2,sort_keys=True);f.write('\n')
    print('PASS_WITH_BOUNDED_LIMITS: components and one saved integrated run; no new run')
