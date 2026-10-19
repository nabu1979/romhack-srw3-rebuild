#!/usr/bin/env python3
"""Collect only the completed bounded trial and preserved input/image checks."""
from pathlib import Path
import hashlib, json, importlib.util
from PIL import Image,ImageChops
H=Path(__file__).resolve().parent;R=H.parents[1]
B=Path('/tmp/srw-hp-classify-native-o2-v1');D=Path('/tmp/srw-hp-classify-square001');OLD=Path('/tmp/srw-hp-drain-square-on001')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def read(p):return json.loads(Path(p).read_text())
def check(r):
 req(r['success'] is False and r['original_feature_harness_success'] is False,'original failed40/2 expectation preserved')
 req(r['scope']==[1,1,0]and r['hp_drain_rows']==[[20,1]]and r['exit_code']==0,'partial application and normal tail')
 req(r['classification_rows']==[[1,0,0,0,1,0]],'bounded observed classification')
 req(r['classification_payload_bounded']and r['battle_result_cleanup_presentation_pass'],'bounded report and prior checks')
 req(r['semantic_events']==['installed','second-resource-ready','restored','audio-cleanup','normal-terminal'],'original lifecycle')
 req(r['publications']==[[0,3,325],[1,2,357]]and r['commit_completions']==1,'original fixed outcome')
 req(r['pending_observed']and r['held_scope']==[1,0,0]and r['held_present']['seq']==1 and r['resumed_present']['seq']==2,'held then resumed presentation')
 req(r['source_state_unchanged']and r['source_fixture_unchanged']and r['source_binary_unchanged'],'inputs preserved')
 req(not r['new_guest_logging']and r['classification_clock_reads']==0,'no additional capture')
 return True
if __name__=='__main__':
 r=read(D/'result.json');check(r);plan=read(B/'build-plan.json');build=read(B/'build-validation.json')
 for p,h in plan['protected_inputs'].items():req(sha(p)==h,'protected input changed')
 for p,h in plan['resources'].items():req(sha(B/p)==h,'copied resource changed')
 req(sha(B/'SRW3_UI_Native_Prototype')==build['binary_sha256']==r['binary_sha256'],'binary pin')
 images={}
 for name in ['before-present.png','after-present.png','completed-present.png']:
  a=Image.open(OLD/name).convert('RGB');b=Image.open(D/name).convert('RGB');diff=ImageChops.difference(a,b)
  images[name]={'size':list(a.size),'all_rgb_equal':a.tobytes()==b.tobytes(),'difference_bbox':diff.getbbox(),'stats_0_0_640_256_equal':a.crop((0,0,640,256)).tobytes()==b.crop((0,0,640,256)).tobytes(),'old_sha256':sha(OLD/name),'new_sha256':sha(D/name)}
 report={'schema':'srw-hp-classify-native-v1','date_utc':'2026-10-19','diagnostic_trial_count':1,'result_sha256':sha(D/'result.json'),'runtime_log_sha256':sha(D/'runtime.log'),'binary_sha256':r['binary_sha256'],'copied_profile_sha256':sha(D/'game.toml'),'prior_partial_trial_result_sha256':sha(OLD/'result.json'),'build_plan_sha256':sha(B/'build-plan.json'),'protected_input_count':len(plan['protected_inputs']),'all_protected_inputs_and_copied_resources_unchanged':True,'original_harness_success':False,'full_two_side_goal_met':False,'functional_result_cleanup_presentation_checks_pass':True,'scope':r['scope'],'original_outcome_and_commit_identical':r['publications']==read(OLD/'result.json')['publications']and r['commit_completions']==1,'semantic_lifecycle_identical':r['semantic_events']==read(OLD/'result.json')['semantic_events'],'added_original_calls':20,'completed_sides':1,'classification':dict(zip(['context','queue','publication','display','accepted','host_unavailable'],r['classification_rows'][0])),'maximum_classifications':2,'maximum_host_bit':1,'new_guest_reads':0,'new_guest_value_output':False,'classification_clock_reads':0,'host_timing_diagnostic_only':r['host_timing'],'performance_comparison_claim':False,'images_vs_frozen_partial_trial':images,'next_prompt_visually_verified':True,'next_prompt_stats':'GM HP575/900 EN80/80','process_exit_code':0,'quit_acknowledgement_success':r['quit_ack'].get('ok',False),'audio':{'original_cleanup_event':True,'voice_omission_count':r['voice_omission_counts'],'settings_changed':False,'dummy_sdl_audio':True,'audible_validation':False},'limits':['Context combines existing callback/plain-memory support, task retirement, epoch/battle, phase/scene, caller registers and saved frame. Exact failed condition is not established.','host_unavailable=0 does not prove plain_word passed; its six existing results feed context.supported.','The rejected opportunity short-circuits before queue/publication/display. HP575 is not implicated or changed.','Classification has no per-side identity. One accepted and one rejected opportunity do not identify which side applied.','Two-side40/2 remains unmet; original success=false is preserved.','This single diagnostic trial is not a speed comparison or whole guest/device/IRQ-state equality proof.']}
 (H/'native-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'classification':report['classification'],'protected':len(plan['protected_inputs']),'images':images,'original_success':False}))
