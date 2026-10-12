#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent read-only audit of the frozen first-episode RAM experiment.

Never launches an emulator or writes a game input. Public output is hashes and
bounded observations. Screens, snapshot/RAM bytes and detailed differences stay
in private directories. Checks use explicit exceptions and survive python -O.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import struct

PIN = {
'app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec',
'bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f',
'cue':'461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0',
'disc':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7',
'exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
'snapshot':'05e307abc3f75be17e2278b9c9c7280aaf2365f458ad91eaf782e50ad165dc22',
'card1':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5',
'card2':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5',
'observer':'cfeb39a8738122762d73496c82dd32c8ea118b23c8c4d9df0620795b5cac9e70',
'runner':'f98d5167ff545437e8db1c5e00bf268b23926fb0bd86509844950f45119fe6e6'}
CHECKPOINTS = ['initial','background-entry','before-title','title-return','event-call','event-return','loop-setup','final']
PATCHES = {0x80010c77:bytes([3,2,0]),0x80010c7c:bytes([1]),0x800a5c08:bytes(4)}
VOICE = 0x0d017001


def require(ok, why):
    if not ok: raise ValueError(why)


def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()

def varint(b,p):
    v=0
    for shift in range(0,70,7):
        require(p<len(b),'snapshot truncated');c=b[p];p+=1;v|=(c&127)<<shift
        if c<128:return v,p
    raise ValueError('snapshot varint excessive')

def fields(b):
    p=0
    while p<len(b):
        tag,p=varint(b,p);n,k=tag>>3,tag&7;require(n>0,'snapshot field zero')
        if k==2:
            size,p=varint(b,p);require(p+size<=len(b),'snapshot field truncated');yield n,k,b[p:p+size];p+=size
        elif k==0:v,p=varint(b,p);yield n,k,v
        elif k in (1,5):p+=8 if k==1 else 4;require(p<=len(b),'snapshot fixed field truncated')
        else:raise ValueError('snapshot unsupported wire')

def snapshot_ram(b):
    mem=[v for n,k,v in fields(b) if (n,k)==(3,2)];require(len(mem)==1,'snapshot memory container')
    ram=[v for n,k,v in fields(mem[0]) if (n,k)==(1,2)];require(len(ram)==1 and len(ram[0])==8388608,'snapshot memory backing')
    return ram[0][:2097152]


def load(root):
    proto=root/'episode-title/map-overlay-prototype';replay=root/'battle-handoff/private/replay/run03'
    app=root/'private/tools/redux/squashfs-root/AppRun'
    paths={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin',
    'cue':root/'private/inputs/disc/srw3.cue','disc':root/'private/inputs/disc/srw3.bin',
    'exe':root/'private/inputs/ps1-extracted/boot.exe','snapshot':replay/'final.snapshot',
    'card1':replay/'new-card1.mcd','card2':replay/'new-card2.mcd',
    'observer':proto/'public/observe_prototype.lua','runner':proto/'public/run_prototype.py'}
    ctx={'current_hashes':{k:file_sha(p) for k,p in paths.items()},'snapshot_ram':snapshot_ram(paths['snapshot'].read_bytes()),
         'exe':paths['exe'].read_bytes(),'observer':paths['observer'].read_text(),'runner':paths['runner'].read_text(),'arms':{}}
    for name in ('baseline','candidate'):
        arm=proto/'private'/(name+'-01');raw=(arm/'events.jsonl').read_bytes()
        a={'run':json.loads((arm/'run.json').read_text()),'events':[json.loads(s) for s in raw.splitlines()],
           'events_sha256':sha(raw),'run_sha256':file_sha(arm/'run.json'),'ram':{},'captures':{},'palettes':{},'pixel_hashes':{},
           'card_hashes':{f'card{i}':file_sha(arm/f'card{i}.mcd') for i in (1,2)}}
        for n in CHECKPOINTS:a['ram'][n]=(arm/(n+'.ram')).read_bytes()
        for p in arm.glob('*.map-palette'):
            n=p.stem;a['palettes'][n]=p.read_bytes();a['captures'][n]=json.loads(p.with_suffix('.json').read_text());a['pixel_hashes'][n]=file_sha(p.with_suffix('.pixels'))
        ctx['arms'][name]=a
    return ctx


def only(events,kind,**match):
    found=[x for x in events if x['kind']==kind and all(x.get(k)==v for k,v in match.items())]
    require(len(found)==1,'unique event '+kind+' '+str(match));return found[0]


def evaluate(ctx):
    require(ctx['current_hashes']==PIN,'source/input hash gate')
    require(sha(ctx['observer'].encode())==PIN['observer'] and sha(ctx['runner'].encode())==PIN['runner'],'observer/runner contents')
    # Manual source review: the only emulator RAM write is the bounded patch loop.
    require(ctx['observer'].count('mem:writeU8At(')==1,'RAM write API count')
    require('pad.clearOverride(B.CIRCLE);hit(\'first_map_loop_setup\'' in ctx['observer'],'controller release at setup')
    require('finished=true;pad.clearOverride(B.CIRCLE)' in ctx['observer'],'controller release at finish')
    require('if loopFrame and frame>=loopFrame+1 then finish(' in ctx['observer'],'one VSync stop source')
    arms=ctx['arms'];b=arms['baseline'];c=arms['candidate'];out={'schema':1,'verdict':'PASS bounded first-episode mechanism; readability acceptance remains open',
      'scope':'One frozen baseline/candidate pair, snapshot continuation, no new execution by auditor',
      'protected_current_and_each_arm_pre_post_sha256':PIN,'arms':{},'limits':[]}
    original_sites={0x80010c77:bytes([0x81,0x12,0x96]),0x80010c7c:bytes([0]),0x800a5c08:struct.pack('<I',0x0c015504)}
    for address,old in original_sites.items():
        off=address-0x80010000+2048
        require(ctx['exe'][off:off+len(old)]==old and b['ram']['initial'][address&0x1fffff:(address&0x1fffff)+len(old)]==old,'original patch site identity')
    allowed={a+i:v for a,data in PATCHES.items() for i,v in enumerate(data)}
    bi=b['ram']['background-entry'];ci=c['ram']['background-entry']
    diffs={0x80000000+i:y for i,(x,y) in enumerate(zip(bi,ci)) if x!=y}
    require(len(bi)==len(ci)==2097152 and diffs==allowed,'exact eight-byte runtime patch boundary')
    require(b['ram']['initial']==c['ram']['initial']==ctx['snapshot_ram'],'snapshot/initial RAM identity')
    placement_lists={};job_lists={};sound_lists={};timings={}
    for name,a in arms.items():
        r=a['run'];e=a['events'];candidate=name=='candidate';budget=8 if candidate else 0
        require(r['mode']==name and r['input_sha256']==r['after_sha256']==PIN and r['inputs_unchanged'],'arm source/protected identity')
        require(r['returncode']==0 and not r['timed_out'] and r['pc_or_register_writes']==0 and r['snapshot_restore'] and not r['disc_patch'],'arm terminal/scope')
        require(r['ram_injection']==candidate and r['frame_bound']==6500,'arm mode/bound')
        require(a['card_hashes']=={k:PIN[k] for k in ('card1','card2')},'private cards unchanged')
        require([x['seq'] for x in e]==list(range(1,len(e)+1)),'event sequence')
        require(all(x['frame']<=y['frame'] and x['cycles']<=y['cycles'] for x,y in zip(e,e[1:])),'event monotonicity')
        require(not any(x['kind']=='observer_error' for x in e),'observer error')
        require(only(e,'observer_armed')['pc_or_gpr_writes']==0 and only(e,'snapshot_restored')['mode']==name,'arm startup')
        pe=[(x['address'],x['length']) for x in e if x['kind']=='patch_applied']
        require(pe==([(p,len(v)) for p,v in PATCHES.items()] if candidate else []),'patch scope')
        require(only(e,'patch_gate_pass')['injected_write_bytes']==budget,'patch budget')
        complete=only(e,'complete');loop=only(e,'first_map_loop_setup')
        require(e[-1] is complete and complete['reason']=='first map-loop setup plus one VSync' and complete['frame']==loop['frame']+1,'stop boundary')
        require(complete['injected_write_bytes']==budget and complete.get('pending_placement') is None,'completion injection/placement')
        require(loop['cpu_pc']==0x8008881c and loop['state']['vm_argument']==0x80010d03 and loop['state']['vm_opcode']==0x84,'first 84/00 setup handler')
        require(a['ram']['loop-setup'][0x10d02:0x10d04]==bytes([0x84,0]),'84/00 setup script')
        require(complete['state']['signals']==0 and complete['state']['vm_depth']==0,'terminal signal/stack')
        for x in [q for q in e if q['kind']=='controller']:
            require(x['button']=='CIRCLE' and (x['frame']-(30 if x['down'] else 40))%80==0 and x['frame']<loop['frame'],'controller schedule')
        fetch=lambda p:only(e,'selected_vm_fetch',fetch_pc=p)
        entry=fetch(0x80010c77);start=fetch(0x80010c87);ret=fetch(0x80010c8c);ev=fetch(0x80010cc8);evret=fetch(0x80010ccd)
        require(entry['state']['overlay_enable0']==entry['state']['overlay_enable1']==0,'stale overlay precondition')
        require(entry['opcode']==(3 if candidate else 0x81),'background command')
        require(start['seq']<ret['seq']<ev['seq']<evret['seq']<loop['seq'],'title/event/loop order')
        require(ev['opcode']==6 and evret['opcode']==0xd0 and evret['state']['vm_depth']==0,'opening event return')
        helper=[x for x in e if x['kind']=='selected_vm_fetch' and x['fetch_pc']==0x8001710f and ev['seq']<x['seq']<evret['seq']]
        require(len(helper)==1 and helper[0]['opcode']==0x82,'opening event helper call')
        clear=[x for x in e if x['kind']=='main_vm_fetch' and x['fetch_pc']==0x80010c92]
        require(len(clear)==1 and clear[0]['opcode']==0x80 and ret['seq']<clear[0]['seq']<ev['seq'],'preserved post-title clear')
        require(a['ram']['event-call'][0x10c92:0x10c95]==bytes([0x80,2,0x3f]),'clear-all36 command retained')
        for n in ['event-call','event-return','loop-setup','final']:
            require(not any(a['ram'][n][0x157b23+i*0x12c]&1 for i in range(36)),'all36 overlay slots disabled')
        for n,m in a['captures'].items():
            if candidate and (n=='before-title' or n.startswith('title-')):
                s=m['state'];require(s['map_flags']&1 and s['overlay_enable0']==s['overlay_enable1']==0,'map/overlay title visibility')
        require(sum(x['kind']=='fullscreen_background_loader' for x in e)==(0 if candidate else 1),'fullscreen background suppressed')
        require(only(e,'title_voice_return')['return_value']==0x6001,'voice handler return protocol')
        only(e,'title_voice_handler');only(e,'title_audio_wait_pass');only(e,'title_job_handler')
        sounds=[x for x in e if x['kind']=='sound_enqueue']
        require(sum(x['command']==VOICE for x in sounds)==(0 if candidate else 1),'dedicated voice count')
        sound_lists[name]=[(x['command'],x['ra']) for x in sounds if x['command']!=VOICE]
        pre=[x for x in e if x['kind'] in ('generated_placement','existing_placement') and 'gpr' in x]
        post=[x for x in e if x['kind'] in ('generated_placement','existing_placement') and 'actual' in x]
        require(collections.Counter(x['kind'] for x in pre)=={'generated_placement':16,'existing_placement':9} and len(post)==25,'placement count')
        require(len({(x['kind'],x['slot']) for x in pre})==25,'placement uniqueness')
        placement_lists[name]=[]
        for x,y in zip(pre,post):
            fields_=('kind','ordinal','slot','address','value')
            require(all(x[k]==y[k] for k in fields_) and y['actual']==x['value'],'placement commit identity')
            require(x['cpu_pc']==(0x800c73ac if x['kind']=='generated_placement' else 0x800c61ec) and y['cpu_pc']==0x800a5c20 and y['seq']==x['seq']+1,'placement delay-slot observation')
            require(x['address']==x['state']['unit_pointer']+16*x['slot'],'placement address')
            placement_lists[name].append(tuple(x[k] for k in fields_)+(x['before'],x['state']['vm_argument']))
        jobs=[x for x in e if x['kind']=='title_job_node'];require(len(jobs)==95,'title glyph job coverage')
        job_lists[name]=[(x['job_pc'],x['opcode'],x['argument'],x['object'],x['object_script']) for x in jobs]
        node=lambda p:only(e,'title_job_node',job_pc=p)
        s14=only(e,'signal_set',signal_argument=0x14);s15=only(e,'signal_set',signal_argument=0x15)
        s4=only(e,'signal_set',signal_argument=4,object=0x801c1b07);s0=only(e,'signal_set',signal_argument=0,object=0x801c1ada)
        ordered=[s14,s15,node(0x801c1aca),node(0x801c1add),s4,s0,node(0x801c1adc),ret]
        require(all(x['seq']<y['seq'] for x,y in zip(ordered,ordered[1:])),'signal14/15 child cleanup4/0 return')
        require(s14['object']==0x801c1ac6,'signal14 producer')
        title_samples=sorted(n for n in a['captures'] if n.startswith('title-') and n!='title-return')
        require(len(title_samples)>8,'multi-frame title capture coverage')
        ref=a['palettes']['before-title'];require(len(ref)==512,'map CLUT span')
        for n in ['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']+title_samples:
            require(a['palettes'][n]==ref,'map CLUT0..15 preservation')
        for n in CHECKPOINTS:
            raw=a['ram'][n];ptr=a['captures'][n]['state']['palette_pointer']&0x1fffff
            require(raw[ptr:ptr+512]==a['palettes'][n],'palette capture/RAM linkage')
        timings[name]={'background_entry':entry['frame'],'title_entry':start['frame'],'signal14':s14['frame'],'signal15':s15['frame'],
            'root_cleanup_start':node(0x801c1aca)['frame'],'child_cleanup_start':node(0x801c1add)['frame'],
            'cleanup_signal4':s4['frame'],'cleanup_signal0':s0['frame'],'title_return':ret['frame'],
            'opening_event_call':ev['frame'],'opening_event_return':evret['frame'],'first_map_setup':loop['frame'],'stop':complete['frame']}
        out['arms'][name]={'events_sha256':a['events_sha256'],'run_sha256':a['run_sha256'],'event_count':len(e),'title_samples':len(title_samples),
         'generated_placements':16,'existing_placements':9,'post_delay_commits':25,
         'generated_slots_and_unit_ids':[[x['slot'],(x['value']>>16)&255] for x in pre if x['kind']=='generated_placement'],
         'existing_slots_and_unit_ids':[[x['slot'],(x['value']>>16)&255] for x in pre if x['kind']=='existing_placement'],'voice_commands':0 if candidate else 1,
         'sound_commands':len(sounds),'title_job_nodes':len(jobs),'job_enqueues':sum(x['kind']=='job_enqueue' for x in e),
         'terminal_cpu_pc':hex(complete['cpu_pc']),'terminal_cycles':complete['cycles'],'frames':timings[name]}
    require(sound_lists['baseline']==sound_lists['candidate'],'other audio sequence/callsite order')
    require(placement_lists['baseline']==placement_lists['candidate'],'deployment identities/order')
    require(job_lists['baseline']==job_lists['candidate'],'title glyph/job identities/order')
    ram_summary={}
    pools={}
    for n in CHECKPOINTS:
        br,cr=b['ram'][n],c['ram'][n];require(len(br)==len(cr)==2097152,'RAM size')
        require(br[0x19a218:0x19a218+4096]==cr[0x19a218:0x19a218+4096],'unit table mismatch')
        require(b['palettes'][n]==c['palettes'][n],'semantic map CLUT cross-arm comparison')
        if n in ('event-call','event-return','loop-setup','final'):
            require(br[0x19141c:0x19c000]==cr[0x19141c:0x19c000],'scenario/state/unit pool equality')
            pools[n]=sha(br[0x19141c:0x19c000])
        changes=[i for i,(x,y) in enumerate(zip(br,cr)) if x!=y]
        bs=b['captures'][n]['state'];cs=c['captures'][n]['state']
        state_diff={k:[bs[k],cs[k]] for k in bs if bs[k]!=cs[k]}
        require(set(state_diff)==({'map_flags','overlay_enable0','overlay_enable1'} if n=='before-title' else {'map_flags'} if n=='title-return' else set()),'semantic state differences')
        ram_summary[n]={'frames':[b['captures'][n]['frame'],c['captures'][n]['frame']],'different_bytes':len(changes),
            'different_4KiB_pages':len({i//4096 for i in changes}),'unit_table_4096_equal':True,'state_differences':state_diff,
            'baseline_ram_sha256':sha(br),'candidate_ram_sha256':sha(cr)}
    # The preservation claim is region-specific; never dismiss broad RAM differences as timers.
    preserved={}
    for lo,hi,label in [(0x80055410,0x80055800,'shared_sound_queue'),(0x800dcfac,0x800dd170,'audio_wait_and_signal_vm'),
      (0x8005c4b4,0x8005c56c,'signal_functions'),(0x800dd214,0x800dd2c0,'title_enqueue_handler'),
      (0x80086d70,0x80086e08,'clear_all36_handler'),(0x800c73a8,0x800c73b0,'generated_JAL_delay'),
      (0x800c61e8,0x800c61f0,'existing_JAL_delay')]:
        x=lo&0x1fffff;y=hi&0x1fffff;ref=b['ram']['initial'][x:y]
        require(all(a['ram'][n][x:y]==ref for a in arms.values() for n in CHECKPOINTS),'preserved code '+label)
        preserved[label]={'range':[hex(lo),hex(hi)],'sha256':sha(ref)}
    for a in arms.values():
        for n in CHECKPOINTS:
            require(a['ram'][n][0xa5c0c:0xa5c20]==b['ram']['initial'][0xa5c0c:0xa5c20],'voice delay-slot and epilogue preserved')
    require(b['ram']['title-return'][0x1c180e:0x1c1bc6]==c['ram']['title-return'][0x1c180e:0x1c1bc6],'title VM/job program retained')
    require(b['pixel_hashes']['event-return']==c['pixel_hashes']['event-return'],'event-return framebuffer equality')
    for arm in arms.values():
        raw=arm['ram']['before-title']
        require(struct.unpack_from('<HH',raw,0x1504bc)==(0x1d,0x1c),'actual map texture pages')
    out['scenario_state_unit_pool']={'range':['0x8019141c','0x8019c000'],'equal_semantic_checkpoint_sha256':pools}
    out['event_return_framebuffer_sha256']=b['pixel_hashes']['event-return']
    out['map_texture_page_state']={'handles':['0x1d','0x1c'],'x_words':[832,768],'y':256,'depth_bits':4}
    out['visual_sample_pixel_sha256']={name:{n:a['pixel_hashes'][n] for n in ('title-0240','title-0270','title-0300')} for name,a in arms.items()}
    g1=only(b['events'],'first_map_loop_setup')['gpr'];g2=only(c['events'],'first_map_loop_setup')['gpr']
    out.update({'ram_comparison':ram_summary,'preserved_code':preserved,'patch':{'changed_bytes':8,'sites':[{ 'address':hex(k),'length':len(v)} for k,v in PATCHES.items()]},
      'map_CLUT':{'indices':[0,15],'colors':256,'bytes':512,'sha256':sha(c['palettes']['before-title']),
      'comparisons':'all title samples within each arm; all semantic checkpoints cross-arm; no equal-wall-frame claim'},
      'placement_sequence_sha256':sha(json.dumps(placement_lists['candidate']).encode()),
      'job_sequence_sha256':sha(json.dumps(job_lists['candidate']).encode()),
      'other_audio_sequence_sha256':sha(json.dumps(sound_lists['candidate']).encode()),
      'first_setup_gpr_differences':{k:[g1[k],g2[k]] for k in g1 if g1[k]!=g2[k]},
      'controller_release':'verified in pinned observer at setup and finish; no separate pad-state event',
      'visual_review':{'candidate_clean_full_title_samples':[{'relative_frame':240,'frame':1259},{'relative_frame':270,'frame':1289}],
      'candidate_fading_full_title_sample':{'relative_frame':300,'frame':1319},'clear_sample_span_frames':30,
      'interpretation':'Independent contact-sheet inspection across eight samples per arm. Two clean full-title samples span 30 frames; snapshots do not prove every intervening frame or exact first/last legibility. Signal14 is a protocol marker, not the first visible full-title frame.'},
      'limits':['Native replacement not demonstrated; original emulator execution with eight RAM-byte edits only.',
      '84/00 is first-map setup, not proof of a unique hardware input-enable flag.',
      'Signal14-to-signal15 wait changes 84 to 1 frame; root cleanup begins 84 versus 2 frames after signal14. Full-title readable duration is not 2 frames.',
      'Sampled images, job identity and CLUT integrity support glyph/map compatibility; no per-frame GPU-write trace or readability acceptance.',
      f"Broad final RAM differs in {ram_summary['final']['different_bytes']} bytes; only named semantic state, code and unit/palette regions were proven equal. Timing/PC/working-buffer differences remain unclassified.",
      'No all-scene, skip/cancel, load/save, native port, or production patch claim.']})
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    require(not os.path.lexists(a.output),'output must be new');out=a.output.resolve();root=a.root.resolve()
    require(out.parent==root/'episode-title/map-overlay-review/public' or out.parent==root/'episode-title/map-overlay-review/private','output must stay in review directory')
    result=evaluate(load(root));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(result['verdict'])

if __name__=='__main__':main()
