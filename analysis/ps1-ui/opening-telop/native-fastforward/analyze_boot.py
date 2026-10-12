# SPDX-License-Identifier: MIT
"""Read-only verification of one copied-disc cold boot and a bounded saved suffix."""
import argparse,collections,json,os,struct
from pathlib import Path
from contract import require,sha
from build_hook import generate,START,END
from policy import extra_update
from analyze import validate_flow,validate_draws,INTRO_DIALOG
from validate_saved import old_module
HERE=Path(__file__).resolve().parent
def analyze(label):
 require(label and all(c.isalnum()or c in '-_'for c in label),'Unsafe label');p=HERE/'private'/label;r=json.loads((p/'run.json').read_text())
 require(r['returncode']==0 and not r['timed_out']and r['inputs_unchanged'],'Incomplete cold boot')
 require(r['start_method']=='natural_disc_boot'and not r['snapshot_loaded']and not r['external_exe_loaded']and r['cpu_register_control']==r['ram_installation']=='none','Startup contract')
 for key,name in [('runner','run_boot.py'),('observer','observe_boot.lua'),('contract','contract.py'),('builder','build_hook.py'),('runner_helpers','run_probe.py')]:require(r['input_sha256'][key]==sha((HERE/name).read_bytes()),'Source mismatch '+key)
 for n,h in r['output_sha256'].items():require(Path(n).name==n and sha((p/n).read_bytes())==h,'Raw hash '+n)
 require(r['output_sha256']['loaded-exe.payload']==r['expected_loaded_exe_payload_sha256'],'Naturally loaded entire EXE payload mismatch')
 require(r['output_sha256']['loaded-scene-block.bin']==r['expected_loaded_scene_block_sha256'],'Naturally loaded selector1 scenario block mismatch')
 ev=[json.loads(l)for l in(p/'events.jsonl').read_text().splitlines()];require([e['seq']for e in ev]==list(range(1,len(ev)+1)),'Event sequence')
 sel=lambda kind:[e for e in ev if e['kind']==kind]
 def one(kind,pred=lambda x:True):
  es=[e for e in sel(kind)if pred(e)];require(len(es)==1,'Unique '+kind);return es[0]
 done=one('complete');require(done is ev[-1]and done['reason']=='task15 cleared and 600 frames of episode introduction','Missing completion');require(not sel('observer_error')and not sel('patch_applied')and not sel('snapshot_restored'),'Observer mutated setup or failed')
 loaded=one('executable_load_observed');verified=one('boot_image_verified');opening=one('opening_entry');require(loaded['seq']<verified['seq']<=opening['seq'],'Natural load order')
 clear=one('task15_registration',lambda x:x['callback']==0);registered=one('task15_registration',lambda x:x['callback']==START)
 steps=sel('logical_step');draw=sel('renderer_call');entry=sel('native_entry');ret=sel('native_return');begins=sel('native_update_entry')
 require([e['logical']for e in steps]==list(range(1,len(steps)+1)),'Logical coverage');require([e['tick']for e in draw]==list(range(1,clear['tick']+1)),'Renderer coverage');require(len(entry)==len(ret)==len(draw),'Callback return coverage')
 groups=collections.defaultdict(list);bgs=collections.defaultdict(list)
 for e in steps:groups[e['tick']].append(e)
 for e in begins:bgs[e['tick']].append(e)
 require(set(groups)==set(bgs)==set(e['tick']for e in draw),'Native update coverage')
 for en,re in zip(entry,ret):
  tick=en['tick'];es=groups[tick];bs=bgs[tick]
  require(en['tick']==re['tick']and en['preserved']==re['preserved']and en['preserved']['gp']==0x8013bcf0,'Native callee-save contract')
  require([e['inner']for e in es]==list(range(1,len(es)+1))and 1<=len(es)<=2,'Update bound')
  require([b['entry_index']for b in bs]==list(range(1,len(bs)+1))and len(bs)==len(es)==re['update_entries'],'Actual native extra entries')
  require([b['used']for b in bs]==([16]if len(bs)==1 else[16,0xffffffff]),'Per-callback native token')
  require(all(b['sp']==en['preserved']['sp']-32 and b['saved_ra']==en['preserved']['ra']and b['saved_s2']==en['preserved']['s2']for b in bs),'Native frame slots')
  require(es[0]['extra_update']==(len(es)==2)and not es[-1]['extra_update'],'Observed/expected extra mismatch')
 for e in steps:require(e['extra_update']==extra_update('candidate',e['inner'],e['pad_held'],e['pad_pressed'],e['signal'],e['skip_active']),'Policy mismatch')
 require(not sel('input_match'),'Cold boot unexpectedly skipped opening')
 signals=[(e['logical']+1,e['signal'])for e in sel('signal_write')];require(signals==[(e['logical'],e['signal'])for e in sel('signal_read')],'Signals lost or duplicated')
 chain=[one('signal_write',lambda e:e['signal']==7),one('signal_read',lambda e:e['signal']==7),one('voice_stop_handler'),one('sound_enqueue',lambda e:e['command']==0x0e000000),clear,one('post_task15_registration',lambda e:e['callback']==0x800e6080),done];require(all(a['seq']<b['seq']for a,b in zip(chain,chain[1:])),'Cleanup chain')
 require(not any(e['command']>>24==13 for e in sel('sound_enqueue')if e['seq']<clear['seq']),'Opening narration request')
 require(all(e['bgm']=={'bank':51,'left':88,'right':88,'sequence':0,'soundbank':1,'state':129}for e in steps),'BGM control changed')
 require(done['frame']-clear['frame']>=600 and done['pad_held']==done['pad_pressed']==0,'Post-opening observation')
 require(done['vm_argument']==0x80016507 and done['vm_opcode']==0xd0 and done['vm_depth']==4 and done['task15']==0x800e6080,'Episode boundary')
 require(sha((p/'final.pixels').read_bytes()[:320*72*2])==INTRO_DIALOG,'Episode dialogue pixels')
 size=16+0xa2c;raw=(p/'logical.bin').read_bytes();require(len(raw)==len(steps)*size,'Logical raw size');states=[]
 for i,e in enumerate(steps):
  o=i*size;require(struct.unpack_from('<4I',raw,o)==tuple(e[k]for k in('frame','tick','logical','inner')),'Logical metadata');states.append(sha(raw[o+16:o+size]))
 raw=(p/'objects.bin').read_bytes();o=0;objects=[];object_rows=[]
 while o<len(raw):
  logical,n=struct.unpack_from('<II',raw,o);o+=8;require(logical==len(objects)+1 and n<=256,'Object metadata');b=bytearray(raw[o:o+128+n*48]);require(len(b)==128+n*48,'Truncated objects');object_rows.append([bytes(b[128+i*48:128+(i+1)*48])for i in range(n)])
  for i in range(n):b[128+i*48+12:128+i*48+22]=bytes(10)
  objects.append(sha(b));o+=len(b)
 require(len(objects)==len(steps),'Object coverage');flow=validate_flow((p/'flow.bin').read_bytes(),len(steps));validate_draws((p/'draws.bin').read_bytes(),draw,object_rows)
 native=generate()[0];ram=(p/'final.ram').read_bytes();require(sha(ram[START&0x1fffff:END&0x1fffff])==sha(native),'Installed code lifetime')
 baseline=old_module().read_run('baseline-r1-held');prefix=len(states)-len(baseline['states']);require(prefix==2,'Expected separately identified two-update startup prefix')
 checks={'natural_exe_payload_exact':True,'natural_selector1_block_exact':True,'no_snapshot_external_exe_cpu_ram_install':True,'native_register_sp_ra_and_actual_bound':True,'renderer_once_per_callback':True,'narration_enqueue_zero':True,'bgm_control_preserved':True,'single_cleanup_chain':True,'intro_dialogue_equal':True,'original_and_copied_inputs_unchanged':True,'suffix_visual_equal':states[prefix:]==baseline['states'],'suffix_objects_equal':objects[prefix:]==baseline['objects'],'suffix_subvm_invocations_equal':[(l-prefix,t,p,op)for l,t,p,op in flow if l>prefix]==baseline['flow'],'suffix_signal_positions_equal':[(l-prefix,s)for l,s in signals]==baseline['summary']['signal_pairs']}
 return {'status':'PASS WITH LIMITS'if all(checks.values())else'FAIL','checks':checks,'callbacks':clear['tick'],'logical_updates':len(states),'extra_updates':sum(e['extra_update']for e in steps),'startup_prefix_updates':prefix,'compared_resume_suffix_updates':len(baseline['states']),'opening_entry_vsync':opening['frame'],'first_callback_vsync':entry[0]['frame'],'cleanup_vsync':clear['frame'],'final_vsync':done['frame'],'signals':signals,'native_sha256':sha(native),'copied_disc_sha256':r['input_sha256']['copied_disc'],'loaded_exe_payload_sha256':r['output_sha256']['loaded-exe.payload'],'loaded_scene_block_sha256':r['output_sha256']['loaded-scene-block.bin'],'raw_sha256':{k:r['output_sha256'][k]for k in('events.jsonl','logical.bin','objects.bin','flow.bin','draws.bin','final.pixels')},'source_sha256':{k:r['input_sha256'][k]for k in('observer','runner','contract','builder','runner_helpers')},'initial_bgm_api':[{k:e[k]for k in('kind','a0','a1','a2','a3')if k in e}for e in ev if e['kind']in('sequence_play','sequence_volume')],'scope':'One natural copied-disc boot through opening and episode1 introduction. Two startup updates are identified separately; equivalence covers the established 5495-update common suffix. No acoustic/hardware/all-input/all-scene claim.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--output',required=True);a=p.parse_args();dst=HERE/'results'/a.output;require(dst.parent.resolve()==(HERE/'results').resolve()and dst.suffix=='.json'and not os.path.lexists(dst),'Fresh output');r=analyze(a.label);dst.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));raise SystemExit(r['status']=='FAIL')
