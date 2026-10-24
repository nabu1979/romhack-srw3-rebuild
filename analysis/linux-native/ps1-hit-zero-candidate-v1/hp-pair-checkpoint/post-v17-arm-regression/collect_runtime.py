"""Read completed private runs; publish aggregate evidence only. No runtime controls."""
from pathlib import Path
import argparse,hashlib,json,re,sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'public/ps1-map-presentation-v1'))
import compare_states as m
D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-arm-regression'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(b,s):
 if not b:raise ValueError(s)
def controls(d):
 rows=[json.loads(x) for x in (d/'controls.jsonl').read_text().splitlines() if x.strip()]
 for x in rows:
  q=x['request'];a=q.get('arguments',{})
  need(q['command'] in {'press','screenshot_file','present_shot','present_shot_seq','savestate','savestate_status','quit'},'control outside allowlist')
  need(isinstance(a,dict) and not {'cmd','id'}&a.keys(),'protocol override')
 return rows
def snapshot(d,n):
 p=d/(n+'.pst');j=read(d/(n+'.json'));need(sha(p)==j['state_sha256'],'snapshot hash')
 ram=m.ram(p);v=m.metrics(ram,[int(x) for x in j['metrics']['actors']]);need(v==j['metrics'],'metrics recomputation')
 return ram,v
ap=argparse.ArgumentParser();ap.add_argument('--cold-endpoint',default='cold-continued');ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
need(a.output.resolve().parent==D and not a.output.exists(),'fresh approved output required')
S=R/'private/run245-arm17-continuation';C=R/'private/run246-arm17-cold'
audit=read(R/'build/arm64-v17/ELF_AUDIT.json');binary=audit['binary_sha256'];need(audit['architecture']=='AArch64' and audit['class']=='ELF64','ARM ELF required')
need(sha(R/'build/arm64-v17/SRW3_ARM64_v17_internal_candidate')==binary,'binary changed')
prep=read(R/'private/project-arm64-v17/PREPARATION.json')
for p,h in prep['inputs'].items():need(sha(R/p)==h,'prepared original input changed')
for p,h in prep['outputs'].items():need(sha(R/'private/project-arm64-v17'/p)==h,'prepared source changed')
for item in audit['closure']:need(sha(R/item['path'])==item['sha256'],'ELF dependency changed')
reports={}
for name,d in [('continuous',S),('cold',C)]:
 need(read(d/'exit.json')['returncode']==0,'runtime not completed successfully')
 preservation=read(d/'preservation.json');need(preservation['all_unchanged'] and all(preservation['files'].values()) and preservation['error'] is None,'launcher preservation/error')
 launch=read(d/'launch.json');need(launch['explicit_QEMU_not_hardware'] and launch['guest_loader_env_unset'],'isolated explicit QEMU required');need(launch['binary_sha256']==binary and sha(R/launch['binary'])==binary,'wrong binary')
 cs=controls(d);loads=[x for x in cs if x['request']['command']=='savestate' and x['request'].get('arguments',{}).get('op')=='load']
 if name=='cold':
  need(not loads,'cold load observed');need(all(x['request'].get('arguments',{}).get('op')=='save' for x in cs if x['request']['command']=='savestate'),'cold savestate not save')
 else:
  need(len(loads)==1 and loads[0]['response'].get('ok') is True,'one initial load required')
  slot=loads[0]['request']['arguments']['slot'];need(any(x['request']['command']=='savestate_status' and x['response'].get('last_op')=='load' and x['response'].get('last_ok')==1 and x['response'].get('last_slot')==slot for x in cs),'load completion receipt absent')
 need(preservation['loads_requested']==len(loads),'launcher/control load mismatch')
 log=(d/'runtime.log').read_text();need(name!='cold' or not re.search(r'savestate:\s*LOAD',log,re.I),'cold runtime load log')
 audits=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in log.splitlines() if '[srw-native-skip]' in l]
 need(all(x.get('token_failure')=='none' for x in audits),'candidate token failure')
 keys=['confirmed','calculation','branch_accept','commit_complete','completed','sequence_reject','source_reject','cancelled','timeline_change']
 counts={k:int(audits[-1][k]) for k in keys} if audits else None
 need('[srw-map-fatal]' not in log,'renderer fatal')
 if name=='continuous':need(log.count('task_pool_snapshot_restored')>=2 and log.count('metadata_restored frame_boundary=1')>=2,'both restoration receipts required')
 if name=='continuous':need(counts and all(counts[k]==v for k,v in {'confirmed':2,'calculation':2,'commit_complete':2,'completed':1,'sequence_reject':0}.items()),'continuous proof absent')
 reports[name]={'runtime_exit':0,'observed_pst_load_count':len(loads),'controls_allowlist_and_no_protocol_override':True,'last_audit_counts':counts,'pool_restore_count':log.count('task_pool_snapshot_restored'),'metadata_restore_count':log.count('metadata_restored frame_boundary=1'),'quit_response_ok':[x['response'].get('ok') for x in cs if x['request']['command']=='quit']}
seed=read(C/'seed.json');need(seed['mode']=='cold' and seed['copied_before_start'] and seed['no_PST_load'],'seed receipt')
card_receipt=read(S/'card-after-exit.json');need(card_receipt['ui_save_complete'] and card_receipt['binary_sha256']==binary and card_receipt['sha256']==seed['sha256'],'completed save receipt')
combat_seed=read(S/'seed.json');need(combat_seed['mode']=='combat' and combat_seed['copied_before_start'],'combat input receipt')
need(sha(R/combat_seed['source'])==combat_seed['sha256'] and sha(S/'saves/openbios/state_8013C000_slot06.pst')==combat_seed['sha256'],'combat input preservation')
need(sha(S/'saves/card1.mcd')==seed['sha256'],'original card changed')
card=(S/'saves/card1.mcd').read_bytes();need(len(card)==131072 and card[:2]==b'MC','card format')
need(all(__import__('functools').reduce(lambda x,y:x^y,card[i:i+127],0)==card[i+127] for i in range(0,16*128,128)),'card directory checksum')
mapram,mapmetrics=snapshot(S,'map-stable');savedram,saved=snapshot(S,'saved-map');coldram,cold=snapshot(C,a.cold_endpoint)
for v in [mapmetrics,saved,cold]:need(v['vm']['operand']==0x80010d03 and v['vm']['depth']==0,'MAP endpoint required')
need(saved['actors'].keys()==cold['actors'].keys(),'selected actor set changed')
raw_equal=saved['actors']==cold['actors'];blink=ammo=0;unknown=[]
for actor,b in saved['actors'].items():
 c=cold['actors'][actor];idx=int(actor)
 for k in b:
  if b[k]==c[k]:continue
  if k=='actor_row_sha256':
   x=m.block(savedram,m.u(savedram,0x8013bd28)+idx*16,16);y=m.block(coldram,m.u(coldram,0x8013bd28)+idx*16,16)
   dif=[i for i in range(16) if x[i]!=y[i]]
   if dif==[3] and x[3]^y[3]==2 and idx in [m.u(savedram,0x80152a3e,1),m.u(coldram,0x80152a3e,1)]:blink+=1;continue
  if k=='ammo_resource_row_sha256':
   row=m.u(savedram,0x8013bd28)+idx*16;dest=m.u(coldram,0x8013bd3c)+0x10a+18*(idx&127)
   if b['HP']==c['HP']==0 and m.u(savedram,row+4)&0x10000000 and m.block(coldram,dest,18)==bytes(18):ammo+=1;continue
  unknown.append((actor,k))
resourcekeys=['action_resource_byte','money','money_aggregate','experience_aggregate']
equality={k:saved[k]==cold[k] for k in resourcekeys};need(all(equality.values()),'persistent resource mismatch')
need(not unknown,'unclassified actor field differences: '+repr(unknown))
report={'schema':'post-v17-arm-continuation-save-cold-aggregate-v1','binary_sha256':binary,'source_unchanged':True,'architecture':'AArch64','execution':'explicit QEMU; not physical hardware','runs':reports,'save_cold':{'cold_endpoint':a.cold_endpoint,'same_binary':True,'original_seed_card_preserved':True,'seed_card_header_directory_checksums_valid':True,'cold_card_final_equal_to_seed':sha(C/'saves/card1.mcd')==seed['sha256'],'all_three_endpoints_MAP':True,'selected_actor_count':len(saved['actors']),'raw_actor_metrics_equal':raw_equal,'persistent_resources_equal':equality,'selected_actor_semantic_and_robot_pilot_fields_equal':True,'selected_actor_blink_only_difference_count':blink,'withdrawn_zero_HP_ammo_zeroed_difference_count':ammo,'unclassified_difference_count':len(unknown)},'limits':['Only selected persistent fields compared; not full RAM, RNG, campaign or physical device/audio equivalence.','Raw actor/ammo inequality is retained; blink/withdrawn-ammo patterns are source-consistent classifications, not newly instrumented writer proofs.','Participants/actions/result scratch are transient and not required to persist across cold startup.','Actual controls and launcher schema exclude PST load/protocol override in this cold run; boot/reset timeline count is retained, not forced to one.','UI save/Continue/phase-menu images require separate visual confirmation; successful runtime exit does not imply quit response success.','No raw game data, individual actor values, state/input/card hashes are published. This is the current v17 checkpoint verification, not a new feature or full campaign proof.']}
D.mkdir(exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report['save_cold']))
