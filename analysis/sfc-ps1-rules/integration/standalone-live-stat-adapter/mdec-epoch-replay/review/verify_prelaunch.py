#!/usr/bin/env python3
"""Read-only static freeze review. Writes only the independent report.
No game/runner import or launch; explicit checks remain active under python -O.
"""
import hashlib, importlib.util, json, pathlib, sys
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[1];P=ROOT/'private'
OLD=P/'phase81-semantic-route-gate';NEW=P/'phase82-semantic-replay';OWNER=P/'phase82-owner-observer';RUN=NEW/'prepared-01'
sys.path.insert(0,str(P/'phase81-independent-review'))
spec=importlib.util.spec_from_file_location('reviewed_phase81_verifier',P/'phase81-independent-review/verify_run.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
checks={}
def need(ok,name):
 checks[name]=bool(ok)
 if not ok:raise ValueError(name)
def sha(p):
 with pathlib.Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text())
def swap(s):
 if isinstance(s,dict):return {k:swap(v) for k,v in s.items()}
 if isinstance(s,list):return [swap(v) for v in s]
 if isinstance(s,str):return s.replace('/phase81-semantic-route-gate','/phase82-semantic-replay').replace('/phase78-owner-observer','/phase82-owner-observer')
 return s
def main():
 oldowner=(P/'phase78-owner-observer/owner_observer.lua').read_text();newowner=(OWNER/'owner_observer.lua').read_text()
 expected=oldowner.replace("need(s.mdec_uploads<2 and s.mdec_total<4,'mdec_table_count')","need(s.mdec_uploads<2,'mdec_table_count')").replace("need(s.mdec_epoch<2,'too_many_mdec_epochs');",'')
 line="  out('dma_admitted',{channel=ch,madr=madr,bcr=bcr,chcr=command,bytes_upper_bound=bytes,chain_nodes=nodes,pre_start=true})"
 expected=expected.replace(line,line+"\n  if ch==0 then out('mdec_table_uploaded',{mdec_epoch=s.mdec_epoch,mdec_uploads=s.mdec_uploads,mdec_total=s.mdec_total,madr=madr,bytes_upper_bound=128,pre_start=true}) end")
 line="    need(s.mdec_epoch==0 or s.mdec_uploads==2,'incomplete_prior_mdec_epoch');s.mdec_epoch=s.mdec_epoch+1;s.mdec_uploads=0;s.mdec_command=0"
 expected=expected.replace(line,line+"\n    out('mdec_epoch_started',{mdec_epoch=s.mdec_epoch,mdec_uploads=s.mdec_uploads,mdec_total=s.mdec_total,pc=at})")
 need(newowner==expected,'production_exact_two_cap_removals_two_observation_events_only')
 for n in ['owner_manifest.lua','owner_manifest.json','generate_manifest.py','test_gpu_readback.lua','run_host_tests.py']:
  need((OWNER/n).read_bytes()==(P/'phase78-owner-observer'/n).read_bytes(),'unchanged_owner_permission_artifact:'+n)
 for n in ['native_observer.lua','resource_observer.lua','state_route_gate.lua','stage_evidence.py','offline_replay.py','test_native_observer.lua','test_resource_gate.lua','test_state_route_gate.lua']:
  need((NEW/n).read_bytes()==(OLD/n).read_bytes(),'unchanged_semantic_artifact:'+n)
 need((NEW/'continuous_glue.lua').read_text()==(OLD/'continuous_glue.lua').read_text().replace('PHASE81_RUN','PHASE82_RUN'),'glue_only_phase_environment_identifier_changed')
 oldrunner=(OLD/'run_continuous.py').read_text()
 expected_runner=oldrunner.replace("OWNER=PRIVATE/'phase78-owner-observer'","OWNER=PRIVATE/'phase82-owner-observer'").replace('Fresh private phase81','Fresh private phase82').replace('phase81-continuous-','phase82-continuous-').replace('phase81-parent-native-authorization-v1','phase82-parent-native-authorization-v1').replace('PHASE81_RUN','PHASE82_RUN').replace('phase80_save_readback','phase81_save_readback').replace("env.pop('PHASE80_RUN',None);env.update","env.pop('PHASE80_RUN',None);env.pop('PHASE81_RUN',None);env.update")
 need((NEW/'run_continuous.py').read_text()==expected_runner,'runner_only_owner_path_phase_identifiers_prior_readback_gate_rebased')
 oldcfg=prior.Literals((OLD/'prepared-01/config.lua').read_text()).parse();cfg=prior.Literals((RUN/'config.lua').read_text()).parse()
 need(cfg==swap(oldcfg),'entire_config_only_output_module_reference_paths_rebased')
 need(cfg['frames']==36900 and cfg['event_cap']==100000 and cfg['log_byte_cap']==67108864 and len(cfg['actions'])==224 and len(cfg['rows'])==49,'fixed_frame_event_log_input_route_bounds')
 need(read(NEW/'state-route-policy.json')==swap(read(OLD/'state-route-policy.json')),'unchanged_policy_after_reference_path_rebase')
 need(read(NEW/'stage-field-evidence.json')==read(OLD/'stage-field-evidence.json'),'unchanged_stage_field_evidence')
 freeze=read(RUN/'freeze.json');oldfreeze=read(OLD/'prepared-01/freeze.json')
 for p,h in oldfreeze['protected_sha256'].items():need(sha(p)==h,'phase81_protected:'+p)
 for p,h in freeze['protected_sha256'].items():need(sha(p)==h,'phase82_protected:'+p)
 for p,h in read(NEW/'runner-source-freeze.json').items():need(sha(ROOT/p)==h,'runner_frozen:'+p)
 getter='8e0e8f4388f8b5174a193a2028e40e21407464de6a284c7f0e49be9395c37ffe'
 need(freeze['getter_binary_sha256']==oldfreeze['getter_binary_sha256']==getter==sha(P/'phase77-redux-fifo-build/getter-source/pcsx-redux'),'unchanged_getter_binary')
 need(freeze['media_manifest_sha256']==oldfreeze['media_manifest_sha256']==sha(P/'phase76-standalone-media/build-01/build-manifest-final.json'),'unchanged_media_manifest')
 need(freeze['owner_module_sha256']==sha(OWNER/'owner_observer.lua'),'current_owner_pinned')
 source=(NEW/'run_continuous.py').read_text()
 for name,needle in [('wall_timeout',"if elapsed>3000:failure='wall_timeout'"),('runtime_log_limit',"elif (output/'runtime.log').stat().st_size>63*1024**2:failure='runtime_log_cap'"),('fresh_cards',"need(not (output/'new-card1.mcd').exists() and not (output/'new-card2.mcd').exists(),'Fresh disposable memory cards required')"),('no_restart',"need(not (output/'launch-started.json').exists(),'This prepared replay already attempted; no restart')")]:need(needle in source,'unchanged_run_boundary:'+name)
 need(not any((RUN/n).exists() for n in ['launch-started.json','new-card1.mcd','new-card2.mcd','stop.json','complete.json','result.json']),'no_current_launch_or_cards_prelaunch')
 host=read(NEW/'host-gate.json');need(host.get('runner_host_gate_pass') is True and host.get('semantic_route_host_gate_pass') is True,'builder_runner_and_semantic_gates')
 report={'schema':'phase82-independent-prelaunch-v1','status':'STATIC_FREEZE_PASS_HOST_REPLAY_SEPARATE','checks_passed':sum(checks.values()),'checks_total':len(checks),'freeze_sha256':sha(RUN/'freeze.json'),'config_sha256':sha(RUN/'config.lua'),'owner_sha256':sha(OWNER/'owner_observer.lua'),'host_gate_sha256':sha(NEW/'host-gate.json'),'prior_protected_count':len(oldfreeze['protected_sha256']),'current_protected_count':len(freeze['protected_sha256']),'reviewer_launched_game':False,'reviewer_guest_writes':False,'scope':'Only lifetime MDEC count caps removed; unchanged per-epoch table and safety predicates. Counters log reset and admission; upload events are pre-start observations. Finite host readiness only.'}
 suffix='optimized' if sys.flags.optimize else 'normal';(OUT/('prelaunch-'+suffix+'.json')).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
