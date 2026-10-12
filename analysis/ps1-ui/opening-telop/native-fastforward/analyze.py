# SPDX-License-Identifier: MIT
"""Validate fresh private runtime runs; emit only aggregate facts and hashes."""
import argparse,collections,hashlib,json,os,struct
from pathlib import Path
from contract import require,sha
from policy import extra_update
HERE=Path(__file__).resolve().parent
INTRO='73d5e1430951de57d9510fcf466d807c207e3432da6d6868d131c17916fd25bf'
INTRO_DIALOG='65df98376ed8e825ab788ffad1d15b24594a2bdd97ba92d1b899fb4db70449ce'
def validate_flow(raw,count):
 require(len(raw)%16==0,'Partial flow')
 rows=list(struct.iter_unpack('<4I',raw));require(rows,'Empty flow')
 groups=collections.defaultdict(list)
 for logical,thread,ptr,opcode in rows:
  require(1<=logical<=count and 0<=thread<16 and opcode<=0x19,'Flow bounds')
  groups[logical].append(thread)
 require(list(groups)==list(range(1,count+1)),'Missing/reordered logical flow')
 for threads in groups.values():
  require(set(threads)==set(range(16)) and threads==sorted(threads),'Missing/reordered thread invocation')
 return rows

def validate_visual(raw,last_frame):
 size=4+0xa2c;require(len(raw)==last_frame*size,'Visual coverage mismatch')
 require([struct.unpack_from('<I',raw,o)[0]for o in range(0,len(raw),size)]==list(range(1,last_frame+1)),'Visual frames missing/reordered')

def validate_draws(raw,draw_events,object_rows):
 require(len(raw)%64==0,'Partial rendered-object record')
 groups=collections.defaultdict(list);visible=[]
 for o in range(0,len(raw),64):
  f,t,l,idx=struct.unpack_from('<4I',raw,o);b=raw[o+16:o+64]
  groups[t].append((f,l,idx,b));visible.append((l,idx,struct.unpack_from('<H',b,22)[0]))
 require(set(groups)<=set(e['tick']for e in draw_events),'Unestablished draw callback')
 for e in draw_events:
  objs=object_rows[e['logical']-1]
  expected=[i for i,b in enumerate(objs)if not struct.unpack_from('<I',b)[0]&0x8000]
  actual=groups.get(e['tick'],[])
  require([x[2]for x in actual]==expected,'Draw object coverage/order mismatch')
  for f,l,idx,b in actual:
   require((f,l)==(e['frame'],e['logical']),'Draw frame/logical mismatch')
   require(b[:12]+b[22:]==objs[idx][:12]+objs[idx][22:],'Draw object data mismatch')
 require(visible,'No established rendered objects')
 return visible

def read_run(label):
 require(label and all(c.isalnum()or c in '-_' for c in label),'Unsafe label')
 p=HERE/'private'/label;r=json.loads((p/'run.json').read_text())
 for role,name in [('observer','observe.lua'),('runner','run_probe.py'),('contract','contract.py'),('builder','build_hook.py'),('loader','fixture_loader.lua')]:require(r['input_sha256'][role]==sha((HERE/name).read_bytes()),'Source mismatch: '+role)
 require(r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Run incomplete or inputs changed')
 for name,h in r['output_sha256'].items():
  require(Path(name).name==name and name not in ('.','..'),'Unsafe output name')
  require(sha((p/name).read_bytes())==h,'Output hash mismatch')
 require({'logical.bin','objects.bin','draws.bin','flow.bin','events.jsonl','visual.bin','final.pixels','final.ram'}<=r['output_sha256'].keys(),'Missing raw coverage')
 events=[json.loads(s)for s in (p/'events.jsonl').read_text().splitlines()]
 require([e['seq']for e in events]==list(range(1,len(events)+1)),'Broken sequence')
 require(not any(e['kind']=='observer_error'for e in events),'Observer error')
 select=lambda k:[e for e in events if e['kind']==k]
 def one(k,pred=lambda e:True):
  rows=[e for e in select(k)if pred(e)];require(len(rows)==1,'Unique event missing: '+k);return rows[0]
 done=one('complete');require(done is events[-1] and done['reason']=='task15 cleared and 600 frames of episode introduction','Missing completion')
 clear=one('task15_registration',lambda e:e['callback']==0)
 chain=[one('signal_write',lambda e:e['signal']==7),one('signal_read',lambda e:e['signal']==7),one('voice_stop_handler'),one('sound_enqueue',lambda e:e['command']==0x0e000000),clear,one('post_task15_registration',lambda e:e['callback']==0x800e6080),done]
 require(all(x['seq']<y['seq']for x,y in zip(chain,chain[1:])),'Cleanup order mismatch')
 steps=select('logical_step');draw=select('renderer_call');frames=select('frame_state')
 require([e['logical']for e in steps]==list(range(1,len(steps)+1)),'Logical update gap')
 require([e['tick']for e in draw]==list(range(1,clear['tick']+1)),'Renderer not exactly once per display callback')
 require(len({e['frame']for e in draw})==len(draw),'Renderer repeated in one Vsync')
 require([e['frame']for e in frames]==list(range(1,done['frame']+1)),'Frame sample gap')
 require(all(extra_update(r['mode'],e['inner'],e['pad_held'],e['pad_pressed'],e['signal'],e['skip_active'])==e['extra_update']for e in steps),'Policy differs from observed runtime')
 require(all(not e['extra_update']for e in steps if e['signal']!=0),'Signal overwritten by added update')
 require(all(not e['extra_update']for e in steps if e['skip_active']),'Accelerated skip cleanup')
 groups=collections.defaultdict(list)
 for e in steps:groups[e['tick']].append(e)
 require(set(groups)=={e['tick']for e in draw},'Logical callback coverage mismatch')
 for e in draw:require(e['logical']==groups[e['tick']][-1]['logical'],'Draw does not use final logical state')
 for tick,es in groups.items():
  require([e['inner']for e in es]==list(range(1,len(es)+1)) and len(es)<=2,'Inner multiplicity')
  require(es[0]['extra_update']==(len(es)==2) and not es[-1]['extra_update'],'Reentry contract')
  require(len({e['sp']for e in es})==1,'Reentry CPU stack drift')
 # Intermediate logical state is captured before the one real renderer call.
 raw=(p/'logical.bin').read_bytes();size=16+0xa2c
 require(len(raw)==len(steps)*size,'Logical state count mismatch')
 states=[]
 for i,e in enumerate(steps):
  o=i*size;require(struct.unpack_from('<4I',raw,o)==tuple(e[k]for k in ('frame','tick','logical','inner')),'Logical metadata mismatch');states.append(sha(raw[o+16:o+size]))
 # Ignore only renderer-materialized shape cache bytes +0x0c..0x15.
 raw=(p/'objects.bin').read_bytes();o=0;obj=[];counts=[];object_rows=[]
 while o<len(raw):
  logical,n=struct.unpack_from('<II',raw,o);o+=8;require(logical==len(obj)+1 and n<=256,'Object metadata');b=bytearray(raw[o:o+128+n*48]);require(len(b)==128+n*48,'Truncated objects')
  object_rows.append([bytes(b[128+i*48:128+(i+1)*48])for i in range(n)])
  for i in range(n):b[128+i*48+12:128+i*48+22]=bytes(10)
  obj.append(sha(b));counts.append(n);o+=len(b)
 require(len(obj)==len(steps),'Object capture coverage')
 # Opcode/argument pointer stream includes every invocation, including waits.
 raw=(p/'flow.bin').read_bytes();flow=validate_flow(raw,len(steps));flow_hash=sha(raw)
 validate_visual((p/'visual.bin').read_bytes(),clear['frame'])
 visible=validate_draws((p/'draws.bin').read_bytes(),draw,object_rows)
 # Ordered changes of each rendered object/shape ID, independent of frame timing.
 visible_changes={};last={}
 for logical,idx,shape in visible:
  if last.get(idx)!=shape:visible_changes.setdefault(idx,[]).append(shape);last[idx]=shape
 signals=[(e['logical']+1,e['signal'])for e in select('signal_write')]
 require(signals==[(e['logical'],e['signal'])for e in select('signal_read')],'Signal read/write preservation')
 require([e['clip']for e in select('case_return')]==[s for _,s in signals if s in range(1,7)],'Signal branch returns')
 require(not any(e['command']>>24==13 for e in select('sound_enqueue') if e['seq']<clear['seq']),'Voice request during opening')
 require(one('patch_applied')['changed_bytes']==6,'Narration patch boundary')
 require(done['frame']-clear['frame']>=600,'Missing post-cleanup observation')
 require(done['vm_argument']==0x80016507 and done['vm_opcode']==0xd0 and done['vm_depth']==4 and done['task15']==0x800e6080,'Episode introduction mismatch')
 require(done['pad_held']==done['pad_pressed']==0,'Input not released at finish')
 meta=json.loads((p/'final.json').read_text());require((meta['width'],meta['height'],meta['bpp'])==(320,232,0),'Final image format')
 require(sha((p/'final.pixels').read_bytes()[:320*72*2])==INTRO_DIALOG,'Final introduction dialog pixels mismatch')
 require(all(e['bgm']=={'bank':51,'left':88,'right':88,'sequence':0,'soundbank':1,'state':129}for e in steps),'Opening BGM control changed')
 entries=select('native_entry');returns=select('native_return');begins=select('native_update_entry')
 require(len(entries)==len(returns)==len(draw),'Native callback entry/return coverage')
 for entry,returned in zip(entries,returns):
  require(entry['tick']==returned['tick'] and entry['preserved']==returned['preserved'],'Native register return mismatch')
  require(entry['preserved']['gp']==0x8013bcf0,'Native GP alias mismatch')
  require(entry['seq']<returned['seq'],'Native return order')
  local=[e for e in begins if e['tick']==entry['tick']]
  require([e['entry_index']for e in local]==list(range(1,len(local)+1))and 1<=len(local)<=2,'Native actual update multiplicity')
  require(len(local)==len(groups[entry['tick']])==returned['update_entries'],'Native entry/endpoint disagreement')
  require([e['used']for e in local]==([16]if len(local)==1 else [16,0xffffffff]),'Native counter initialization/bound')
  require(all(e['saved_ra']==entry['preserved']['ra']and e['saved_s2']==entry['preserved']['s2']and e['sp']==entry['preserved']['sp']-32 for e in local),'Native stack frame contract')
 require(r['cpu_register_control']=='none','Unexpected debugger CPU control')
 summary={'label':label,'mode':r['mode'],'case':r['case'],'callbacks':clear['tick'],'logical_updates':len(steps),'cleanup_frame':clear['frame'],'final_frame':done['frame'],'extra_updates':sum(e['extra_update']for e in steps),'signal_pairs':signals,'input_matches':[{k:e[k]for k in ('frame','tick','logical','mask','effective_input')}for e in select('input_match')],'input_consumers':done['input_consumers'],'renderer_calls':len(draw),'native_register_sp_ra_and_bound_verified':True,'single_cleanup_chain':True,'inputs_unchanged':r['inputs_unchanged'],'final_pixel_sha256':r['output_sha256']['final.pixels'],'final_dialog_sha256':INTRO_DIALOG,'final_full_pixels_match_old':r['output_sha256']['final.pixels']==INTRO,'source_sha256':{k:r['input_sha256'][k]for k in ('observer','runner','contract')},'raw_sha256':{k:r['output_sha256'][k]for k in ('events.jsonl','logical.bin','objects.bin','flow.bin','draws.bin')},'logical_state_sequence_sha256':sha(''.join(states).encode()),'object_state_sequence_sha256':sha(''.join(obj).encode()),'flow_sequence_sha256':flow_hash,'rendered_object_shape_changes_sha256':sha(json.dumps(visible_changes,sort_keys=True).encode()),'bgm_api':[{k:e[k]for k in ('kind','a0','a1','a2','a3')if k in e}for e in events if e['kind']in ('sequence_play','sequence_volume')],'sound_commands':[e['command']for e in select('sound_enqueue')],'final_bgm':done['bgm']}
 return {'summary':summary,'states':states,'objects':obj,'steps':steps,'flow':flow,'visible_changes':visible_changes,'run':r,'events':events}

def compare(baseline,candidate):
 require(baseline!=candidate,'Same run cannot be a comparison')
 a,b=read_run(baseline),read_run(candidate);aa,bb=a['summary'],b['summary']
 require(aa['mode']=='baseline'and bb['mode']=='candidate','Comparison roles reversed or same')
 require((aa['case'],bb['case']) in {('r1-held','r1-held'),('r1-held','natural'),('r1-held','r1-toggle'),('start-conflict','start-conflict'),('circle-conflict','circle-conflict')},'Unestablished comparison cases')
 same_natural=not aa['input_matches'] and not bb['input_matches']
 checks={'same_fixed_inputs':all(a['run']['input_sha256'][k]==b['run']['input_sha256'][k]for k in a['run']['input_sha256']), 'same_bgm_api':aa['bgm_api']==bb['bgm_api'],'same_sound_commands':aa['sound_commands']==bb['sound_commands'],'same_final_bgm':aa['final_bgm']==bb['final_bgm']}
 require(aa['extra_updates']==0,'Baseline accelerated')
 require((bb['extra_updates']==0)==(bb['case']=='natural'),'Required acceleration presence/absence')
 if same_natural:
  checks['expected_callback_timing']=(bb['callbacks']==aa['callbacks']if bb['case']=='natural'else bb['callbacks']<aa['callbacks'])
  checks.update({'all_logical_visual_states_equal':a['states']==b['states'],'all_logical_object_states_equal':a['objects']==b['objects'],'all_subvm_invocations_equal':a['flow']==b['flow'],'same_signal_logical_positions':aa['signal_pairs']==bb['signal_pairs'],'same_rendered_object_shape_change_order':a['visible_changes']==b['visible_changes']})
 else:
  require(len(aa['input_matches'])==len(bb['input_matches'])==1,'Expected one skip input')
  for x in (a,b):
   match=x['summary']['input_matches'][0];signal=x['summary']['signal_pairs'][-1]
   checks[x['summary']['mode']+'_skip_64_logical_updates']=signal[0]-(match['logical']+1)==64
  prefix=min(aa['input_matches'][0]['logical'],bb['input_matches'][0]['logical'])
  checks['pre_skip_common_logical_states_equal']=a['states'][:prefix]==b['states'][:prefix]
 return {'passed':all(checks.values()),'checks':checks,'baseline':aa,'candidate':bb,'scope':'Limited runtime debugger prototype. Logical visual/object/script equivalence is not a full-pixel or readable-body audit.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('baseline');p.add_argument('candidate');p.add_argument('--output',required=True);a=p.parse_args()
 dst=HERE/'results'/a.output;require(dst.parent.resolve()==(HERE/'results').resolve()and dst.suffix=='.json'and not os.path.lexists(dst),'Fresh numerical output required')
 r=compare(a.baseline,a.candidate);dst.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'passed':r['passed'],'checks':r['checks']},indent=2))
 raise SystemExit(0 if r['passed'] else 1)
