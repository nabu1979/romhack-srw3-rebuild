#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only hard gates for the one integrated boot and explicitly bounded comparisons."""
import argparse,collections,json,struct,sys
from pathlib import Path
from build_integrated import ROOT,PRIVATE,HERE,need,load,digest,sha,read_at
sys.path.insert(0,str(ROOT/'frames/native-prototype/public'))
import analyze_native as fn
prev=load(ROOT/'frames/runtime-prototype/public/analyze_runtime.py','integrated_previous_analyzer','45377979d6eccb1036000ef4ac520d13bf17626dfc0326833241eeb6a86138c2')
sys.path.insert(0,str(ROOT/'opening-telop/native-fastforward'))
from policy import extra_update
from analyze import validate_flow,validate_draws
from build_hook import generate,START,END

def events(p):return [json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
def sel(ev,kind):return [x for x in ev if x['kind']==kind]
def one(ev,kind,pred=lambda x:True):
 a=[x for x in sel(ev,kind) if pred(x)];need(len(a)==1,'Unique '+kind);return a[0]
def visual_states(p,steps):
 raw=(p/'logical.bin').read_bytes();size=16+0xa2c;need(len(raw)==len(steps)*size,'Logical coverage');out=[]
 for i,e in enumerate(steps):
  o=i*size;need(struct.unpack_from('<4I',raw,o)==tuple(e[k] for k in ('frame','tick','logical','inner')),'Logical ordinal');out.append(raw[o+16:o+size])
 return out

def opening_checks(run,ne):
 p=run/'opening';ev=events(p);nr=json.loads((run/'run.json').read_text());done=one(ev,'complete');need(done is ev[-1] and not sel(ev,'observer_error'),'Opening completion')
 for a,b in zip(ev,ev[1:]):need(b['seq']==a['seq']+1,'Event sequence')
 loaded=one(ev,'executable_load_observed');verified=one(ev,'boot_image_verified');entry=one(ev,'opening_entry');reg=one(ev,'task15_registration',lambda x:x['callback']==START);clear=one(ev,'task15_registration',lambda x:x['callback']==0)
 need((entry['frame'],reg['frame'],clear['frame'])==(5670,6077,8495),'Observed causal opening/cleanup boundary changed')
 post=one(ne,'vm_fetch',lambda x:x['fetch']==0x80192319 and x['frame']==8496);need(post['frame']==clear['frame']+1,'Post-clear boundary')
 need(loaded['seq']<verified['seq']<=entry['seq']<reg['seq']<clear['seq'],'Natural startup order')
 expected=(PRIVATE/'build-01/boot.exe').read_bytes()[2048:];need((p/'loaded-exe.payload').read_bytes()==(run/'loaded-exe.payload').read_bytes()==expected,'Both natural whole EXE reads');need(digest(p/'loaded-scene-block.bin')==nr['expected_scene_block_sha256'],'Natural whole selector1 block')
 steps=sel(ev,'logical_step');beg=sel(ev,'native_update_entry');en=sel(ev,'native_entry');ret=sel(ev,'native_return');draw=sel(ev,'renderer_call');need(len(en)==len(ret)==len(draw),'One renderer/return per callback')
 groups=collections.defaultdict(list);bg=collections.defaultdict(list)
 for e in steps:groups[e['tick']].append(e)
 for e in beg:bg[e['tick']].append(e)
 need([e['logical'] for e in steps]==list(range(1,len(steps)+1)),'Logical steps contiguous');need([e['tick'] for e in draw]==list(range(1,len(draw)+1)),'Renderer ticks contiguous')
 for a,b in zip(en,ret):
  t=a['tick'];ss=groups[t];bs=bg[t];need(a['tick']==b['tick'] and a['preserved']==b['preserved'] and a['preserved']['gp']==0x8013bcf0,'Saved registers/return')
  need([e['inner'] for e in ss]==list(range(1,len(ss)+1)) and 1<=len(ss)<=2,'Native update bound');need(len(ss)==len(bs)==b['update_entries'],'Entry count');need([x['used'] for x in bs]==([16] if len(bs)==1 else [16,0xffffffff]),'Native per-callback token');need(all(x['sp']==a['preserved']['sp']-32 and x['saved_ra']==a['preserved']['ra'] and x['saved_s2']==a['preserved']['s2'] for x in bs),'Stack frame contract');need(ss[0]['extra_update']==(len(ss)==2) and not ss[-1]['extra_update'],'Observed extra entry')
 for e in steps:need(e['extra_update']==extra_update('candidate',e['inner'],e['pad_held'],e['pad_pressed'],e['signal'],e['skip_active']),'Extra update oracle')
 inputmatch=one(ev,'input_match');need(inputmatch['frame']>=8430 and inputmatch['frame']<=8432,'Existing START accepted');need(inputmatch['pad_held']&8 and inputmatch['pad_held']&0x800,'R1 and START conflict covered')
 afterskip=[x for x in steps if x['seq']>inputmatch['seq']];need(afterskip and not any(x['extra_update'] for x in afterskip),'Skip priority')
 hold=[e for e in steps if 6202<=e['frame']<6260];released=[e for e in steps if 6262<=e['frame']<8400];need(any(e['extra_update'] for e in hold),'R1 acceleration observed');need(released and not any(e['extra_update'] for e in released),'R1 release resumes normal speed')
 signalw=one(ev,'signal_write',lambda x:x['signal']==7);signalr=one(ev,'signal_read',lambda x:x['signal']==7);stop=one(ev,'voice_stop_handler');stopcmd=one(ev,'sound_enqueue',lambda x:x['command']==0x0e000000);posttask=one(ev,'post_task15_registration',lambda x:x['callback']==0x800e6080)
 chain=[inputmatch,signalw,signalr,stop,stopcmd,clear,posttask];need(all(a['seq']<b['seq'] for a,b in zip(chain,chain[1:])),'Single skip cleanup chain')
 need(not sel(ev,'voice_handler') and not any(x['command']>>24==13 for x in sel(ev,'sound_enqueue')),'Narration excluded');need(all(x['bgm']=={'bank':51,'left':88,'right':88,'sequence':0,'soundbank':1,'state':129} for x in steps),'Opening BGM preserved')
 states=visual_states(p,steps);ref=ROOT/'opening-telop/native-fastforward/private/native-cold-boot-v1';re=events(ref);rs=visual_states(ref,sel(re,'logical_step'));prefix=sum(x['seq']<inputmatch['seq'] for x in steps);need(states[:prefix]==rs[:prefix],'Before-skip logical visual prefix exact')
 flow=validate_flow((p/'flow.bin').read_bytes(),len(steps));rf=validate_flow((ref/'flow.bin').read_bytes(),len(rs));need([x for x in flow if x[0]<=prefix]==[x for x in rf if x[0]<=prefix],'Before-skip subVM flow exact')
 raw=(p/'objects.bin').read_bytes();o=0;rows=[]
 while o<len(raw):
  l,n=struct.unpack_from('<II',raw,o);o+=8;need(l==len(rows)+1 and n<=256,'Object ordinal');b=raw[o:o+128+n*48];need(len(b)==128+n*48,'Object bounds');rows.append([b[128+i*48:128+(i+1)*48] for i in range(n)]);o+=len(b)
 need(len(rows)==len(steps),'Object coverage');validate_draws((p/'draws.bin').read_bytes(),draw,rows)
 native=generate()[0];ram=(run/'final.ram').read_bytes();need(ram[START&0x1fffff:END&0x1fffff]==native,'Native callback lifetime')
 return {'entry_frame':entry['frame'],'first_callback_frame':reg['frame'],'callbacks':len(en),'logical_updates':len(steps),'extra_updates':sum(x['extra_update'] for x in steps),'r1_held_acceleration_observed':True,'r1_release_normal_speed_observed':True,'r1_plus_start_priority_observed':True,'input_match_frame':inputmatch['frame'],'cleanup_frame':clear['frame'],'postclear_frame':post['frame'],'before_skip_visual_and_flow_logical_prefix':prefix,'narration_requests':0,'bgm_control_preserved':True,'native_callback_exact':True,'native_callee_save_and_stack_contract':True,'renderer_once_per_callback':True,'loaded_scene_block_sha256':digest(p/'loaded-scene-block.bin'),'scope':'Opening finite prefix and existing START skip, not full unskipped narration sequence'}

def analyze():
 run=PRIVATE/'integrated-01';nr=json.loads((run/'run.json').read_text());ne=events(run);base=ROOT/'frames/runtime-prototype/private/baseline-02';frames=ROOT/'frames/native-prototype/private/native-01';ramref=ROOT/'frames/runtime-prototype/private/candidate-02';fe=events(frames)
 need(nr['returncode']==0 and not nr['timed_out'] and nr['inputs_unchanged'],'Successful single run');need(nr['emulator_launch_count']==1 and nr['pc_or_register_writes']==0 and not nr['ram_injection'] and not nr['snapshot_restore'] and not nr['external_executable'],'Natural-only startup')
 for k,n in [('observer','observe_frames.lua'),('opening_observer','observe_opening.lua'),('entry_observer','observe_integrated.lua'),('runner','run_integrated.py')]:need(nr['input_sha256'][k]==digest(HERE/n),'Runtime source changed '+k)
 end=ne[-1];need(end['kind']=='complete' and end['reason']=='upper/lower/face progression, both closed plus120' and end['closed']==10202 and end['frame']==10322,'Dialogue close+120');need(end['upper_seen'] and end['lower_seen'] and end['atlas_loads']==2 and end['conflicts']==end['write_bytes']==0,'Coverage/ownership')
 op=opening_checks(run,ne);boundary=op['postclear_frame']
 a=[{k:v for k,v in e.items() if k!='seq'} for e in fe if e['frame']>=boundary];b=[{k:v for k,v in e.items() if k!='seq'} for e in ne if e['frame']>=boundary]
 # complete.transfer_counts is cumulative from boot, not a suffix event field.
 # Separate and account for its one known pre-boundary difference; never erase other fields.
 ta=a[-1]['transfer_counts'];tb=b[-1]['transfer_counts'];key='LoadImage:0:480:256:32:80068e6c'
 need({k:(ta.get(k),tb.get(k)) for k in ta.keys()|tb.keys() if ta.get(k)!=tb.get(k)}=={key:(8027,7999)},'Only bounded cumulative transfer difference')
 def suffix_transfers(rows):
  return sum(x['kind']=='gpu_transfer' and x['api']=='LoadImage' and (x['x'],x['y'],x['w'],x['h'],x['ra'])==(0,480,256,32,0x80068e6c) for x in rows)
 sa,sb=suffix_transfers(a),suffix_transfers(b);need(sa==sb and sa>0,'Equal post-boundary CLUT transfers')
 transfer_difference={'key':key,'whole_boot_frames_only':ta[key],'whole_boot_integrated':tb[key],'post_boundary_both':sa,'pre_boundary_frames_only':ta[key]-sa,'pre_boundary_integrated':tb[key]-sb,'pre_boundary_delta':tb[key]-ta[key],'precise_cause_within_changed_opening_not_isolated':True}
 a[-1]=dict(a[-1]);b[-1]=dict(b[-1]);a[-1].pop('transfer_counts');b[-1].pop('transfer_counts')
 pcs=fn.compare_event_paths(a,b,frozenset({'controller','progress','state_change','map_change','complete','both_closed'}));pc_kinds=collections.Counter(x['kind'] for x,y in zip(a,b) if x.get('pc')!=y.get('pc'))
 review=load(ROOT/'ui-review/title-frames/review_boundaries.py','integrated_border_decoder','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e');f=(ROOT/'private/f-ui-reference/extracted/boot.exe').read_bytes();need(sha(f)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','F reference');fa,_=review.decode_lz(read_at(f,0x80036bb0,8192));fm,_=review.decode_lz(read_at(f,0x8004d8b8,8192));expected=fn.border_pixels(fa,fm);need(len(expected)==5882,'Border expected count')
 names=sorted(p.stem for p in base.glob('capture-*.json'))+['initial','final'];need(len(names)==119 and set(names)==set(p.stem for p in run.glob('capture-*.json'))|{'initial','final'},'All119 captures present')
 border=face=text=zero=matched=0;activecount=collections.Counter();pre=[];raster_differences=[]
 for stem in names:
  nm=json.loads((run/(stem+'.json')).read_text());bm=json.loads((base/(stem+'.json')).read_text());fm=json.loads((frames/(stem+'.json')).read_text());n=(run/(stem+'.pixels')).read_bytes();b=(base/(stem+'.pixels')).read_bytes();ref=(frames/(stem+'.pixels')).read_bytes();active={l:nm['state']['layers'][str(l)]['active'] for l in (0,1)}
  for l,y in ((0,152),(1,8)):
   if active[l]:border+=fn.check_border(n,expected,y);activecount[l]+=1
  font=(run/(stem+'.font')).read_bytes();oldfont=(base/(stem+'.font')).read_bytes();zero+=not any(font)
  if font!=oldfont:
   need(not any(active.values()),'Active dialogue raster buffer differs')
   raster_differences.append({'frame':nm['frame'],'active_dialogue_frames':0,'changed_bytes':sum(x!=y for x,y in zip(font,oldfont)),'old_sha256':sha(oldfont),'new_sha256':sha(font),'whole_screen_identical':n==ref,'raster_pointer':nm['state']['raster']})
  if nm['frame']<boundary:
   need(not any(active.values()),'Uncompared active frame before causal boundary');pre.append({'frame':nm['frame'],'pixel_sha256':sha(n),'frames_only_pixel_sha256':sha(ref),'different_pixels':sum(x!=y for x,y in zip(struct.unpack('<74240H',n),struct.unpack('<74240H',ref)))});continue
  matched+=1;need(nm==fm,'Post-clear full capture metadata');need(n==ref==(ramref/(stem+'.pixels')).read_bytes(),'Post-clear all pixels exact');face+=fn.check_face_outside(b,n,active)
  bp=(base/(stem+'.palette')).read_bytes();np=(run/(stem+'.palette')).read_bytes();off=0x1200+7*32;need(bp[:off]+bp[off+32:]==np[:off]+np[off+32:],'Non-bank7 palettes');text+=fn.check_text_colors(b,n,bp,active)
  bu=(base/(stem+'.ui')).read_bytes();nu=(run/(stem+'.ui')).read_bytes()
  for l in (0,1):
   for db in (0,1):
    o=l*0xed4+0x5ec+db*20;need(bu[o+4:o+20]==nu[o+4:o+20],'Face geometry/primitive')
 need([(x['frame'],x['changed_bytes'],x['whole_screen_identical']) for x in raster_differences]==[(8535,8156,True)],'Only disclosed inactive raster difference')
 need(matched==111 and len(pre)==8 and dict(activecount)=={1:93,0:89},'All affected samples hard gate')
 p=prev.primitives((run/'primitives.bin').read_bytes());fp=prev.primitives((frames/'primitives.bin').read_bytes());rp=prev.primitives((ramref/'primitives.bin').read_bytes());pp=[x for x in p if x[0]>=boundary];need(pp==[x for x in fp if x[0]>=boundary]==[x for x in rp if x[0]>=boundary],'Post-clear every primitive')
 bp=[x for x in prev.primitives((base/'primitives.bin').read_bytes()) if x[0]>=boundary];need(len(bp)==len(pp),'Original primitive coverage');same=frameonly=0
 for b,n in zip(bp,pp):
  need(b[:3]==n[:3] and len(b[3])==len(n[3]),'Primitive frame/address/caller')
  if b[3]==n[3]:same+=1
  else:need(b[1]==0x800715d4 and b[3][:8]==n[3][:8] and b[3][12:]==n[3][12:],'Only frame UV CLUT');frameonly+=1
 atlas=(run/'candidate_atlas.bin').read_bytes()
 for i in (1,2):need((run/f'atlas-natural-{i}.bin').read_bytes()==atlas,'Natural atlas')
 for fr in (1672,5668):need((run/f'atlas-upload-{fr}.bin').read_bytes()==prev.uploaded_pixels(atlas),'Natural atlas all448tiles')
 return {'status':'PASS WITH LIMITS','scope':'One integrated private trial; all-feature/hardware completion not claimed','startup':{k:nr[k] for k in ('emulator_launch_count','returncode','timed_out','wall_seconds','inputs_unchanged','ram_injection','pc_or_register_writes','snapshot_restore','external_executable')},'opening':op,'dialogue':{'both_closed_frame':end['closed'],'final_frame':end['frame'],'close_tail':120,'target_map_loads':end['map_copies'],'native_map_verifications':len(sel(ne,'native_map_verified')),'portrait_calls':end['portrait_calls'],'capture_total':119,'preclear_intentionally_time_shifted_captures':pre,'preclear_no_active_dialogue_frames':True,'strict_same_frame_postclear_capture_pairs':matched,'all_postclear_pixels_equal_frames_native_and_ram':True,'raster_buffers_equal':119-len(raster_differences),'inactive_raster_differences':raster_differences,'active_dialogue_raster_buffers_equal':True,'raster_zero':zero,'raster_nonzero':119-zero,'rawfont_bytes_per_capture':90112,'active_frame_borders':sum(activecount.values()),'active_layer_counts':dict(activecount),'F_border_opaque_pixels':border,'face_pixels':face,'font_color_text_pixels':text,'pixel_mismatches_in_hard_gates':0,'non_bank7_palette_equal':True,'primitive_count_postclear':len(pp),'original_exact_primitives':same,'frame_uv_clut_only_primitives':frameonly,'common_postclear_events':len(a),'asynchronous_pc_differences':len(pcs),'asynchronous_pc_difference_kinds':dict(pc_kinds),'all_other_postclear_event_fields_equal':True,'instruction_lockstep_claimed':False,'cumulative_transfer_difference':transfer_difference,'atlas_natural_loads':2,'atlas_uploads_verified':2,'non_target_conflicts':0},'hashes':{'disc':nr['input_sha256']['disc'],'exe':nr['input_sha256']['exe'],'events':digest(run/'events.jsonl'),'opening_events':digest(run/'opening/events.jsonl'),'primitives':digest(run/'primitives.bin')}}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=analyze()
 with a.output.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
 print('PASS WITH LIMITS: all integrated finite hard gates')
