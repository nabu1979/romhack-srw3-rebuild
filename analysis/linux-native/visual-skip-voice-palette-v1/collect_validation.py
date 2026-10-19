#!/usr/bin/env python3
"""Summarize completed approved fixed trials; never contacts or executes a guest."""
from pathlib import Path
import hashlib,json
from PIL import Image,ImageChops
H=Path(__file__).resolve().parent;R=H.parents[1];B=Path('/tmp/srw-voice-palette-native-o2-v1')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n')
plan=read(B/'build-plan.json')
for p,v in plan['protected_inputs'].items():
 if sha(p)!=v:raise ValueError('protected input changed')
for n,h in plan['resources'].items():
 if sha(B/n)!=h:raise ValueError('copied resource changed')
build=read(B/'build-validation.json')
if sha(B/'SRW3_UI_Native_Prototype')!=build['binary_sha256']:raise ValueError('built binary changed')
write(H/'build-validation.json',build)
names={'normal':'visual-voice-palette-normal001','square_on':'visual-voice-palette-square-on001','square_off':'visual-voice-palette-square-off001'}
results={};raw={}
fields=['binary_sha256','state_sha256','fixture_sha256','square','success','exit_code','scope','publications','commit_completions','wait_applications','semantic_events','semantic_lifecycle_pass','palette4_opt_in','palette4_installations','palette4_expectation_pass','voice_omission_opt_in','voice_omission_counts','voice_omission_expectation_pass','source_state_unchanged','source_binary_unchanged','source_fixture_unchanged','sfc_finish_before_visual_end','overlay_cache_enabled','new_guest_logging','host_timing','before_present','held_present','held_scope','resumed_present','completion_present']
for mode,name in names.items():
 d=R/'private'/name;r=read(d/'result.json');raw[mode]=r
 if not r['success']:raise ValueError('trial failed')
 results[mode]={k:r[k] for k in fields if k in r}
 results[mode].update(private_run=name,result_sha256=sha(d/'result.json'),runtime_log_sha256=sha(d/'runtime.log'),image_sha256={p.name:sha(p) for p in sorted(d.glob('*.png'))},copied_profile_sha256=sha(d/'game.toml'))
comparisons={}
for left,right in [('normal','square_on'),('square_off','square_on')]:
 row={}
 for f in ['before-present.png','after-present.png','completed-present.png']:
  a=Image.open(R/'private'/names[left]/f).convert('RGB');b=Image.open(R/'private'/names[right]/f).convert('RGB');diff=ImageChops.difference(a,b)
  row[f]={'size':list(a.size),'all_rgb_equal':a.tobytes()==b.tobytes(),'difference_bbox':diff.getbbox(),'stats_region_0_0_640_256_equal':a.crop((0,0,640,256)).tobytes()==b.crop((0,0,640,256)).tobytes()}
 comparisons[left+'_vs_'+right]=row
on=raw['square_on']['host_timing'];off=raw['square_off']['host_timing']
report={'schema':'srw-voice-palette-native-validation-v1','date_utc':'2026-10-19','same_binary_three_sequential_trials':True,'execution_order':['normal','square_off','square_on'],'results':results,'images':comparisons,'timing_comparison':{'scope':'external observed begin through normal-end plus resumed presentation','on_wall_seconds':[on['wall_seconds_lower'],on['wall_seconds_upper']],'off_wall_seconds':[off['wall_seconds_lower'],off['wall_seconds_upper']],'observed_wall_reduction_seconds':[off['wall_seconds_lower']-on['wall_seconds_upper'],off['wall_seconds_upper']-on['wall_seconds_lower']],'on_process_cpu_seconds':on['cpu_seconds'],'off_process_cpu_seconds':off['cpu_seconds'],'all_process_threads':True,'trials_per_condition':1,'begin_poll_seconds':0.05,'end_poll_seconds':0.1,'cpu_tick_seconds':0.01,'endpoint_read_brackets_are_not_total_scope_error_bounds':True,'no_per_call_clocks_or_component_profiler':True,'general_speedup_claim':False},'normal_next_prompt_and_menu_visually_checked':True,'next_prompt_stats':'GM HP575/900 EN80/80','final_full_images_identical':all(v['completed-present.png']['all_rgb_equal'] for v in comparisons.values()),'image_note':'See exact RGB comparisons and difference bounds above; full guest-state equality is not claimed.','preservation':{'protected_inputs':len(plan['protected_inputs']),'all_unchanged_after_runs':True,'old_binary_unchanged':True,'original_save_unchanged':True,'original_fixture_unchanged':True,'new_binary_unchanged':True,'new_copied_resources_unchanged':True},'audio_contract':{'new_voice_omissions':{'on':raw['square_on']['voice_omission_counts'],'off':raw['square_off']['voice_omission_counts']},'existing_requests_discarded':False,'audio_settings_changed':False,'real_text_FF_retained':True,'original_61_09_and_70_0F_completed':True,'original_audio_cleanup_event':True,'dummy_sdl_audio':True,'audible_listening_validation':False,'no_fake_success_or_completion':True},'new_guest_logging':False,'public_game_images_or_bytes':False,'limits':['Fixed quiet-entry ordinary_hits battle only.','Native interception may omit only a subset; all missed calls remain original playback.','Whole architectural guest state and future random streams were not newly captured or compared.','One sequential pair does not establish stable performance across runs/hardware.','The same binary keeps voice omission enabled in both Square trials; only the palette opt-in differs. Savings from different experiments must not be added.']}
write(H/'native-validation.json',report);print(json.dumps({'all_trials_pass':True,'protected_inputs':len(plan['protected_inputs']),'palette_installations_on':raw['square_on']['palette4_installations'],'palette_installations_off':raw['square_off']['palette4_installations'],'on_wall_seconds':on['wall_seconds_lower'],'off_wall_seconds':off['wall_seconds_lower'],'full_final_images_equal':report['final_full_images_identical']}))
