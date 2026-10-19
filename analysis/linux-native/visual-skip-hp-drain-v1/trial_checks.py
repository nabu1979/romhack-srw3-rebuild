"""Read-only validation of this exact three-trial evidence set, including failure."""
EVENTS=['installed','second-resource-ready','restored','audio-cleanup','normal-terminal']
def check(mode,r):
 def req(v,m):
  if not v:raise ValueError(mode+': '+m)
 square=mode!='normal'
 req(r['exit_code']==0 and r['publications']==[[0,3,325],[1,2,357]] and r['commit_completions']==1 and not r['owned_rejection'],'original battle result and commit')
 req(all(r[k] for k in ['source_state_unchanged','source_binary_unchanged','source_fixture_unchanged','sfc_finish_before_visual_end','semantic_lifecycle_pass']),'preservation and original lifecycle')
 req(r['scope']==([1,1,0] if square else [0,0,0]) and r['semantic_events']==(EVENTS if square else []),'normal lifecycle without cancellation')
 req(r['voice_omission_counts']==([4] if square else []) and r['palette4_installations']==int(square),'unchanged voice/palette configuration')
 req(not r['new_guest_logging'] and not r['profile_clock_instrumentation'],'no new guest logging or component profiling')
 req(r['completion_present']['wrote']==1,'final composed image')
 if square:
  req(r['pending_observed'] and r['held_scope']==[1,0,0] and r['held_present']['seq']==1 and r['resumed_present']['seq']==2 and r['resumed_present']['wrote']==1,'presentation held and resumed')
 if mode=='square_on':
  req(r['hp_drain_opt_in'] and r['hp_drain_rows']==[[20,1]],'exact partial application evidence')
  req(r['success'] is False and r['hp_drain_expectation_pass'] is False,'planned two-side failure must remain false')
 else:
  req(r['success'] is True and r['hp_drain_expectation_pass'] is True and r['hp_drain_rows']==[],'reference pass without replay')
 return {'battle_result_cleanup_and_presentation_checks_pass':True,'original_harness_success':r['success'],'hp_drain_harness_expectation_pass':r['hp_drain_expectation_pass'],'partial_application_preserved':mode=='square_on'}
