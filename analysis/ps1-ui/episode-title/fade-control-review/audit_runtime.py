#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent read-only first-episode trace and RAM boundary audit.

No emulator launch. Raw trace, binary bytes, and private paths stay out of output.
"""
import argparse, copy, hashlib, json, re, struct
from pathlib import Path

def need(value, reason):
    if not value: raise ValueError(reason)

def sha(data): return hashlib.sha256(data).hexdigest()
def rows(p): return [json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
def only(es,kind):
    found=[e for e in es if e['kind']==kind]
    need(len(found)==1,'One '+kind);return found[0]
def fetch(es,address):
    found=[e for e in es if e['kind']=='selected_vm_fetch' and e['fetch_pc']==address]
    need(len(found)==1,'One selected fetch');return found[0]

def trace(es,ref):
    need([e['seq'] for e in es]==list(range(1,len(es)+1)),'Trace sequence')
    need(all(x['frame']<=y['frame'] for x,y in zip(es,es[1:])),'Monotonic game frames')
    need(not any(e['kind']=='observer_error' for e in es),'No observer error')
    end=only(es,'complete')
    need(end is es[-1] and end['reason']=='first map-loop setup plus one VSync','Bounded terminal result')
    need([end[x] for x in ('injected_write_bytes','fade_word_write_operations','fade_byte_write_operations','fade_changed_byte_operations')]==[6,44,176,80],'Runtime write counters')
    expectation={0x80010C7E:(0x46,0,[0,1,2],[1,2,2],[16,16,0]),0x801C182F:(0x47,3,[0,2],[2,2],[256,256]),0x80010C90:(0x46,0,[0,1,2],[1,2,2],[16,16,0])}
    calls={x:0 for x in expectation};active=None;returned=False;site_order=[]
    for e in es:
        kind=e['kind']
        if kind=='fade_patch_applied':
            site=e['site'];need(active is None and site in expectation,'Exact nonoverlapping fade sites')
            sub,depth,phases,_,_=expectation[site];i=calls[site]
            need(i<len(phases) and e['call']==i+1 and e['sub']==sub and e['phase']==phases[i],'Original entry-phase contract')
            st=e['state'];need(st['vm_argument']==site and st['vm_depth']==depth and st['selector']==st['map']==1,'Exact VM scope')
            need(st['cd_pending']==0 and st['cd_state']==2 and st['map_flags']&1 and st['overlay_enable0']==st['overlay_enable1']==0,'Native map readiness')
            need(e['word_count']==(3 if sub==0x46 else 2),'Exact patch-word count')
            calls[site]+=1;active=site;returned=False;site_order.append(site)
        elif kind=='fade_handler_return':
            need(active is not None and e['site']==active and not returned,'One native return per application')
            sub,_,phases,after,coefficient=expectation[active];i=calls[active]-1
            need(e['sub']==sub and e['call']==i+1 and e['phase']==after[i] and e['coefficient']==coefficient[i],'Original return-phase contract')
            need(e['flags']&0x2001==1,'Display enabled; derived-palette selector disabled')
            need(e['return_value']==(0x6002 if i==len(phases)-1 else 0),'Native handler completion protocol');returned=True
        elif kind=='fade_patch_restored':
            need(active is not None and returned and e['site']==active and e['reason']=='normal-return','Each return followed by restoration')
            active=None
    need(active is None and calls=={k:len(v[2]) for k,v in expectation.items()},'All eight handler calls restored')
    need(site_order==[0x80010C7E]*3+[0x801C182F]*2+[0x80010C90]*3,'Three exact callsites in native order')
    need(set(end['fade_completed'])=={str(x) for x in expectation} and all(end['fade_completed'].values()),'All three sites complete')
    jobs=lambda es:[tuple(e[k] for k in ('job_pc','object','object_script','opcode','argument')) for e in es if e['kind']=='title_job_node']
    need(jobs(es)==jobs(ref) and len(jobs(es))==95,'Original 95 title job nodes/order')
    queue=lambda es:[tuple(e['gpr'][k] for k in ('a0','a1','a2','a3','ra')) for e in es if e['kind']=='job_enqueue']
    need(queue(es)==queue(ref),'Original job enqueue identities/order')
    need([e['fetch_pc'] for e in es if e['kind']=='main_vm_fetch']==[e['fetch_pc'] for e in ref if e['kind']=='main_vm_fetch'],'Original main VM order')
    hold=only(es,'title_hold_loaded');committed=only(es,'title_hold_load_committed');held=only(es,'title_hold_complete')
    dec=[e for e in es if e['kind']=='title_hold_decrement']
    need(hold['delay_operand']==180 and hold['counter_value']==committed['actual']==179,'Original 180 delay operand')
    need([(e['ordinal'],e['before'],e['after']) for e in dec]==[(i,180-i,179-i) for i in range(1,180)],'179 ordered countdown updates')
    need(held['decrement_steps']==179 and held['object']==hold['object'],'Same held root completes')
    root=only(es,'title_root_ended');release=only(es,'english_resource_released');ret=fetch(es,0x80010C8C)
    need(held['seq']<root['seq']<release['seq']<ret['seq'] and release['first']==65535 and release['count']==0,'Native cleanup and resource release')
    start=fetch(es,0x80010C87);refstart=fetch(ref,0x80010C87);refret=fetch(ref,0x80010C8C)
    signals=lambda data,lo,hi:[(e['kind'],e['signal_argument'],e['object']) for e in data if e['kind'] in ('signal_set','signal_clear') and lo<=e['seq']<=hi]
    need(signals(es,start['seq'],ret['seq'])==signals(ref,refstart['seq'],refret['seq']),'Original title signals and cleanup ordering')
    bg=fetch(es,0x80010C77);bgref=fetch(ref,0x80010C77)
    sound=lambda es,lo:[(e['command'],e['a1'],e['ra']) for e in es if e['kind']=='sound_enqueue' and e['seq']>=lo]
    need(sound(es,bg['seq'])==sound(ref,bgref['seq']),'Same post-boundary sound commands/arguments/order')
    need(not any(e['kind']=='sound_enqueue' and e['command']==0x0D017001 for e in es),'No dedicated title voice command')
    need(only(es,'title_voice_return')['return_value']==0x6001,'Original voice return')
    idle=only(es,'title_audio_wait_pass')['state'];need([idle[k] for k in ('queue_count','cd_pending','cd_state')]==[0,0,2],'Shared sound wait completes when idle')
    for kind in ('bgm_sequence_play','bgm_sequence_volume'):
        bgm=lambda es,lo:[tuple(e['gpr'][k] for k in ('a0','a1','a2')) for e in es if e['kind']==kind and e['seq']>=lo]
        need(bgm(es,bg['seq'])==bgm(ref,bgref['seq']),'Same BGM dispatch '+kind)
    placement_count=0
    for kind,count in (('generated_placement',16),('existing_placement',9)):
        project=lambda es:[tuple(e[k] for k in ('ordinal','slot','address','before','value')) for e in es if e['kind']==kind]
        pre=project(es);need(pre==project(ref) and len(pre)==count,'Placement identities '+kind)
        post=[e for e in es if e['kind']=='placement_committed' and e['placement_kind']==kind]
        need([(e['ordinal'],e['slot'],e['address'],e['actual']) for e in post]==[(x[0],x[1],x[2],x[4]) for x in pre],'Every placement committed');placement_count+=count
    call=fetch(es,0x80010CC8);back=fetch(es,0x80010CCD);loop=only(es,'first_map_loop_setup');inp=only(es,'post_setup_input_sample')
    entries=[e for e in es if e['kind']=='selected_vm_fetch' and e['fetch_pc']==0x8001710F and call['seq']<e['seq']<back['seq']]
    need(len(entries)==1,'Exactly one event entrance within call/return');inside=entries[0]
    need(ret['seq']<call['seq']<inside['seq']<back['seq']<loop['seq']<end['seq'],'Normal event call/return ordering')
    need(inside['state']['vm_stack'].get('0')==0x80010CCD and end['state']['vm_depth']==0,'Normal event continuation and stack return')
    need(loop['state']['vm_argument']==0x80010D03 and loop['state']['vm_opcode']==0x84 and end['frame']==loop['frame']+1,'First normal map setup plus one VSync')
    need(inp['host_circle_override_cleared'] and inp['pad_held']==0,'Controller override released and latch clear')
    return {'fade_calls':[3,2,3],'restored_calls':8,'title_job_nodes':95,'job_enqueues':len(queue(es)),'hold_operand':180,'subsequent_hold_updates':179,'committed_placements':placement_count,'sound_commands':len(sound(es,bg['seq'])),'native_event_return':True,'title_start_frame':fetch(es,0x80010C87)['frame'],'title_return_frame':ret['frame'],'event_call_frame':call['frame'],'event_return_frame':back['frame'],'final_frame':end['frame']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    es,ref=rows(a.run),rows(a.reference);result=trace(es,ref)
    r=json.loads((a.run/'run.json').read_text())
    need(r['returncode']==0 and not r['timed_out'] and r['input_sha256']==r['after_sha256'] and r['inputs_unchanged'],'Successful bounded run and unchanged inputs')
    need(r['emulator_launch_count']==1 and r['pc_or_register_writes']==0 and not r['snapshot_restore'] and not r['permanent_exe_patch'],'Single coldboot RAM-only candidate')
    hashes={}
    for key,file in [('runner','run_preview.py'),('observer','observe_native.lua'),('entry_observer','observe_entry.lua')]:
        hashes[file]=sha((a.source/file).read_bytes());need(hashes[file]==r['input_sha256'][key],'Executed source identity')
    observer=(a.source/'observe_native.lua').read_text()
    need(not re.search(r'regs\.(?:pc|GPR[^\n;]*)\s*=',observer),'No PC/GPR assignment')
    need(observer.count('mem:writeU32At(')==1 and observer.count('mem:writeU8At(')==1 and 'mem:writeU16At(' not in observer,'Only scoped instruction writer and geometry writer')
    patches={0x800D99B8:0x10400004,0x800D99D8:0x34822000,0x800D99E0:0x24020100,0x800D9C28:0x90430001,0x800D9C58:0x2403FFFE}
    for stem in ('background-entry','before-title','title-return','event-call','event-return','loop-setup','final'):
        ram=(a.run/(stem+'.ram')).read_bytes();need(len(ram)==0x200000,'Full RAM boundary')
        need(all(struct.unpack_from('<I',ram,addr&0x1FFFFFFF)[0]==word for addr,word in patches.items()),'Original instructions at boundary')
    state=[]
    for stem in ('event-call','event-return','loop-setup','final'):
        x=(a.run/(stem+'.ram')).read_bytes();y=(a.reference/(stem+'.ram')).read_bytes()
        need(x[0x19A218:0x19C000]==y[0x19A218:0x19C000],'7656-byte gameplay region equality')
        state.append({'boundary':stem,'gameplay_bytes_equal':0x19C000-0x19A218,'all_ram_differing_bytes':sum(i!=j for i,j in zip(x,y))})
    x=(a.run/'sprite-definitions-before.bin').read_bytes();y=(a.run/'sprite-definitions-after.bin').read_bytes()
    need(len(x)==len(y)==910,'Complete 65 title definitions')
    need([i for i,(j,k) in enumerate(zip(x,y)) if j!=k]==[i*14+n for i in (13,22,24) for n in (6,7)],'Six English dimension bytes only')
    need(x==(a.reference/'sprite-definitions-before.bin').read_bytes() and y==(a.reference/'sprite-definitions-after.bin').read_bytes(),'Same whole Japanese-title resource')
    negative=[]
    for label,kind,field,value in [('missing_restore','fade_patch_restored','kind','ignored'),('wrong_phase','fade_handler_return','phase',99),('short_hold','title_hold_loaded','delay_operand',179),('wrong_placement','placement_committed','actual',0)]:
        damaged=copy.deepcopy(es);e=next(e for e in damaged if e['kind']==kind);e[field]=value
        try:trace(damaged,ref)
        except ValueError:negative.append(label)
        else:raise ValueError('Mutation accepted: '+label)
    baseline={'title_start_frame':fetch(ref,0x80010C87)['frame'],'title_return_frame':fetch(ref,0x80010C8C)['frame'],'event_call_frame':fetch(ref,0x80010CC8)['frame'],'event_return_frame':fetch(ref,0x80010CCD)['frame'],'final_frame':only(ref,'complete')['frame']}
    report={'passed':True,'scope':'Independent read-only review of one recorded first-episode cold boot','contract':result,'reference_timeline':baseline,'frame_advances':{key:baseline[key]-result[key] for key in baseline},'source_sha256':hashes,'events_sha256':sha((a.run/'events.jsonl').read_bytes()),'runtime_guard_mutations_rejected':negative,'original_instructions_at_seven_boundaries':True,'six_english_geometry_bytes_preserved':True,'state_comparisons':state,'limits':['No new emulator run was started by this review.','No all-RAM or all-pixel equivalence claim; intentionally changed frame timing changes palette cycling and other transient state.','Sound dispatch order was compared; sample-exact synchronization and subjective listening were not tested.','Abort restoration was reviewed in code, not exercised as a runtime fault-injection test.','No all-episode, skip/cancel, save/load, real-hardware, or persistent patch acceptance.']}
    a.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
