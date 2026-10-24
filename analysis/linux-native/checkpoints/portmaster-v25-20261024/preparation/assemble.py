#!/usr/bin/env python3
"""Assemble the reviewed private PortMaster v25 distribution; never runs game/network tools."""
from pathlib import Path, PurePosixPath
import argparse,hashlib,json,re,shutil,stat,subprocess,zipfile
R=Path(__file__).resolve().parents[2]; P=Path(__file__).resolve().parent
O=R/'private/arm64-v25-owner-build'; B=O/'SRW3_ARM64_v25_owner_trial'; T=R/'private/arm64-v4-tooling/target'
D='analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/'
ROOT='srw3-skip-v25'; NAME='SRW3_PortMaster_skip_v25_20261024.zip'
LIBS=('libSDL2-2.0.so.0','libwebp.so.6','libz.so.1','libstdc++.so.6','libgcc_s.so.1')
COMPANIONS=('bios/openbios.bin','bios/OpenBIOS.LICENSE','assets/psxrecomp.png','psx_execution/SRW3_UI_Native_Prototype/profile.h','psx_execution/SRW3_UI_Native_Prototype/manifest.json')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def blob(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def runtime(q):
 need(q.get('runtime_exit')==0 and q.get('token_failure')=='none','runtime failure')
 for k in ('binary_preserved','pool_exact_restore','metadata_restore','hp_matches_original_results','map_direction_operations_accepted','continued_map_depth_zero'):need(q.get(k) is True,'runtime '+k)
 need(q.get('commit_complete',0)>=1 and q.get('sequence_reject')==0,'runtime commit')
 keys=('same_input_original_preserved','binary_preserved','successful_loads','ordinary_positive_pair_original_outcome','recovery_mask','actual_recovery_observed','number_roots','pool_exact_restore','metadata_restore','commit_complete','completed','timeline_change','sequence_reject','token_failure','legacy_source_reject_nonzero','hp_matches_original_results','map_direction_operations_accepted','continued_map_depth_zero','runtime_exit','quit_response_busy_recorded_separately','eightframe_square_accepted_once','new_recovery_visuals_or_paired_control_claimed')
 result={k:q[k]for k in keys if k in q}
 need(all(type(v) in (bool,int,str) for v in result.values()),'runtime aggregate values')
 need(all(not isinstance(v,str)or(k=='token_failure'and v=='none')for k,v in result.items()),'unexpected runtime text')
 return result


def arm_runtime(q,expected_hash):
 need(q.get('schema')=='post-v25-arm-continuation-save-cold-aggregate-v1','ARM aggregate schema')
 need(q.get('binary_sha256')==expected_hash and q.get('source_unchanged')is True and q.get('binary_unchanged')is True,'ARM binary/source preservation')
 need(q.get('non_none_token_failure_count')==0,'ARM token failure')
 runs={}; audit_keys=('confirmed','calculation','branch_accept','commit_complete','completed','sequence_reject','source_reject','cancelled','timeline_change')
 for name,loads in [('continuous',1),('cold',0)]:
  r=q['runs'][name];need(r.get('runtime_exit')==0 and r.get('observed_pst_load_count')==loads,'ARM runtime/load evidence')
  counts=r['last_audit_counts']
  if name=='continuous':need(counts['commit_complete']>=2 and counts['completed']>=1 and counts['sequence_reject']==0 and r['pool_restore_count']>=2 and r['metadata_restore_count']>=2,'ARM continuous commit/restore')
  cleaned=None if counts is None else {k:counts[k]for k in audit_keys}
  need(cleaned is None or all(type(v)is int and v>=0 for v in cleaned.values()),'audit count types')
  runs[name]={'runtime_exit':0,'observed_pst_load_count':loads,'last_audit_counts':cleaned,'pool_restore_count':r['pool_restore_count'],'metadata_restore_count':r['metadata_restore_count'],'quit_response_ok':r['quit_response_ok']}
  need(all(type(v)is bool for v in runs[name]['quit_response_ok']),'quit response types')
 s=q['save_cold']; truekeys=('same_binary','original_seed_card_preserved','seed_card_header_directory_checksums_valid','cold_card_final_equal_to_seed','all_three_endpoints_MAP','selected_actor_semantic_and_robot_pilot_fields_equal')
 need(all(s.get(k)is True for k in truekeys),'ARM persistent/Continue checks')
 resources=('action_resource_byte','money','money_aggregate','experience_aggregate')
 need(all(s['persistent_resources_equal'].get(k)is True for k in resources),'ARM resource comparison')
 need(s['unclassified_difference_count']==0,'unclassified ARM persistence difference')
 sc={k:True for k in truekeys};sc['persistent_resources_equal']={k:True for k in resources}
 for k in ('selected_actor_count','selected_actor_blink_only_difference_count','withdrawn_zero_HP_ammo_zeroed_difference_count','unclassified_difference_count'):
  need(type(s[k])is int and s[k]>=0,'ARM count type');sc[k]=s[k]
 need(type(s['raw_actor_metrics_equal'])is bool,'raw equality type');sc['raw_actor_metrics_equal']=s['raw_actor_metrics_equal']
 ui=q.get('ui_verified',{}); uikeys=('map_after_skip_verified','save_complete_dialog','cold_title_continue','map_controls_after_continue')
 need(all(ui.get(k)is True for k in uikeys),'ARM UI evidence still pending parent review')
 return {'binary_sha256':expected_hash,'source_unchanged':True,'binary_unchanged':True,'non_none_token_failure_count':0,'runs':runs,'save_cold':sc,'ui_verified':{k:True for k in uikeys}}

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--source-commit',required=True);ap.add_argument('--source-save-receipt',type=Path,required=True)
 ap.add_argument('--arm-summary',type=Path,required=True);ap.add_argument('--arm-launch',type=Path,required=True)
 ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--assemble-reviewed',action='store_true',required=True)
 a=ap.parse_args();need(re.fullmatch('[a-f0-9]{40}',a.source_commit),'full source commit')
 def inp(p):
  q=p if p.is_absolute()else R/p
  need(q.is_file()and not q.is_symlink()and R in q.resolve().parents,'unsafe input '+str(q));return q
 saved=read(inp(a.source_save_receipt));need((saved.get('main')or(saved.get('commit')if saved.get('main_verified')is True else None))==a.source_commit,'saved main mismatch')
 oldreceipt=saved.get('commit')==a.source_commit and saved.get('readbacks')and all(x.get('match')is True for x in saved['readbacks'])
 newreceipt=saved.get('all_bodies_readback_equal')is True and saved.get('main_and_commit_tree_verified')is True
 finalreceipt=saved.get('commit')==a.source_commit and saved.get('main_verified')is True and type(saved.get('exact_body_readback'))is int and saved['exact_body_readback']>0
 need(oldreceipt or newreceipt or finalreceipt,'saved body/commit readback missing')
 out=a.output_dir if a.output_dir.is_absolute()else R/a.output_dir
 need(not out.exists()and not out.is_symlink()and out.parent.is_dir()and R/'private'in out.resolve().parents,'fresh private output required')
 owner=read(O/'RESULT.json');audit=read(O/'ELF_AUDIT.json');smoke=read(R/'private/arm-v25-owner-smoke/RESULT.json')
 bh=sha(B);need(bh==owner['binary_sha256']==audit['binary_sha256']==smoke['binary_sha256'],'owner identity mismatch')
 need(owner['all_originals_unchanged']and owner['source_inverse_equal']and owner['changed_translation_units']==1,'owner patch proof')
 need(audit['architecture']=='AArch64'and audit['class']=='ELF64'and not audit['private_rpath_present'],'ELF audit')
 need(smoke['smoke_completed']and smoke['observed_no_tcp_listener']and smoke['binary_unchanged']and smoke['returncode']==0 and smoke['error']is None,'owner smoke incomplete')
 xbuild=read(R/'private/skip-final-v25-build/BUILD.json');diag=read(R/'build/arm64-v25/BUILD.json');launch=read(inp(a.arm_launch))
 dh=diag.get('binary_sha256')or diag.get('sha256');need(re.fullmatch('[a-f0-9]{64}',dh or ''),'diagnostic identity missing')
 need(launch.get('binary_sha256')==dh,'ARM tested binary differs')
 diagnostic_path=R/'build/arm64-v25/SRW3_ARM64_v25_internal_candidate';need(sha(diagnostic_path)==dh,'diagnostic changed')
 need(owner['original_hashes'].get(str(diagnostic_path))==dh,'owner was not derived from tested diagnostic')
 xs=runtime(read(R/(D+'skip-final-v25/RUNTIME_SUMMARY.json')));ars=arm_runtime(read(inp(a.arm_summary)),dh)
 static=read(P/'STATIC_INPUTS.json');files={};before={}
 def add(dst,p,mode=0o644,expected=None):
  n=PurePosixPath(dst);need(not n.is_absolute()and '..'not in n.parts and '\\'not in dst,'unsafe member')
  need(dst not in files and p.is_file()and not p.is_symlink(),'duplicate/missing/symlink '+dst)
  h=sha(p);need(expected is None or h==expected,'input changed '+str(p));before[str(p)]=h;files[dst]={'path':p,'mode':mode,'sha256':h,'bytes':p.stat().st_size}
 for dst,row in static['files'].items():
  p=Path(row['source']);p=p if p.is_absolute()else R/p;add(dst,p,row['mode'],row['sha256'])
 add(ROOT+'/srw3-runtime',B,0o755,bh)
 comp=read(O/'COMPANION_FILES.json')
 for n in COMPANIONS:add(ROOT+'/'+n,O/n,expected=comp[n])
 ep=O/(B.name+'.execution.json');need(ep.read_bytes()==(O/COMPANIONS[-1]).read_bytes(),'profile/execution mismatch');add(ROOT+'/srw3-runtime.execution.json',ep)
 closure={str((R/x['path']).resolve()):x for x in audit['closure']};lib_records={}
 dirs=[T/'usr/lib/aarch64-linux-gnu',T/'lib/aarch64-linux-gnu',T/'lib']
 for name in LIBS:
  candidates=[(x/name).resolve()for x in dirs if(x/name).is_file()];need(candidates,'missing target '+name);p=candidates[0]
  need(T in p.parents and str(p)in closure,'library not in final owner closure');row=closure[str(p)]
  need('AArch64'in subprocess.check_output(['readelf','-h',str(p)],text=True),'not target architecture')
  add(ROOT+'/libs/'+name,p,expected=row['sha256']);lib_records[name]={'sha256':row['sha256'],'required_versions':row['required_versions'],'needed':row['needed']}
 source_hashes={}
 for n,h in xbuild['authored_source_hashes'].items():
  need(n.startswith(D+'skip-final-v25/')and Path(n).name in {'native_bridge.cpp','ordinary_numeric_context.h','recipient_resolution.h','ordinary_slot.h'},'source allowlist')
  need(sha(R/n)==h,'source changed');source_hashes[n]=h
 need(source_hashes[D+'skip-final-v25/ordinary_slot.h']=='944f90105f9171111e1d84176ca4b6fd01c374690796c800cac3ebe5654e6c79','required slot fix missing')
 for n in ('presentation.cpp','presentation.h'):
  q=D+'skip-final-v25/'+n;h=sha(R/q);need(h==xbuild['private_source_snapshot_hashes'][n],'Display mismatch');source_hashes[q]=h
 for version,names in [('generic-continuation-v15',('native_binding.cpp','native_binding.h','native_source.cpp','native_source.h')),('ordinary-pair-v10',('no_animation.cpp','no_animation.h'))]:
  for n in names:
   q=D+version+'/'+n;h=sha(R/q);need(h==xbuild['private_source_snapshot_hashes'][n],'retained source mismatch');source_hashes[q]=h
 need(diag['protected_unchanged'] is True and diag['source_snapshot_binary_sha256']==xbuild['sha256'],'ARM baseline/source identity')
 for path,h in source_hashes.items():need(diag['source_snapshot_hashes'].get(Path(path).name)==h,'ARM source differs '+path)
 source={'repository':'nabu1979/romhack-srw3-rebuild','commit':a.source_commit,'commit_scope':'final game authored source snapshot; distribution recipes are separately recorded with this artifact receipt','authored_source_hashes':source_hashes,'diagnostic_arm_sha256':dh,'owner_sha256':bh,'owner_change':'copied main only: omit debug init/sampler startup; inverse proof passed','owner_patched_main_sha256':owner['patched_source_sha256'],'game_generated_sources_bundled':False}
 verification={'schema':'srw3-v25-portmaster-distribution-verification-v1','owner_binary_sha256':bh,'diagnostic_binary_sha256':dh,'same_binary_game_test':False,
 'diagnostic_game_checks':{'x86':xs,'aarch64':ars},'owner_smoke':{k:smoke[k]for k in ('binary_sha256','binary_unchanged','scheduler_reached','stop_method','returncode','smoke_completed','observed_no_tcp_listener','no_state_load','controller_or_audio_tested','cold_title_visual_verified')},
 'launcher_qa':static['qa'],'elf':{'architecture':audit['architecture'],'interpreter':audit['interpreter'],'max_required_versions':audit['max_required_versions'],'private_rpath_present':False,'application_libraries':lib_records},
 'physical_device_tested':False,'audio_listening_tested':False,'full_campaign_tested':False,'new_linked_recovery_live_game_proven':False,
 'limits':['Owner and diagnostic binaries differ only by the reviewed startup calls; owner smoke is not game-path or device proof.','New linked/bit4/recovery/modifier contracts include host-only verification; ordinary representative game regression does not prove every added category.','Final ARM composed captures verify withdrawal and post-skip MAP/menus, not the transient numeric frame. Numeric roots/restoration are logged; earlier-version numeric images remain separate evidence.','Original source-reject counters and any result/snapshot differences are retained in the aggregate evidence.','Current diagnostic v25 save/cold is independently checked; this is not same-owner-binary save/cold equivalence.','Original game input is required separately; no ROM/CHD/retail BIOS/save/PST is bundled.','Stop after this distribution is preserved; remaining feature work is not resumed.']}
 readonly={str(P/'はじめに.txt'):sha(P/'はじめに.txt')};add('はじめに.txt',P/'はじめに.txt')
 generated={'SOURCE_MANIFEST.json':blob(source),'VERIFICATION.json':blob(verification),ROOT+'/mods/state.toml':b'format_version = 2\n'}
 manifest={'schema':'srw3-v25-owner-portmaster-package-v1','source_commit':a.source_commit,'owner_sha256':bh,'private_owner_only':True,'original_game_media_required':True,'user_compiler_required':False,'old_data_overwritten':False,'files':{}}
 for dst,row in files.items():manifest['files'][dst]={k:row[k]for k in ('sha256','bytes','mode')}
 for dst,b in generated.items():manifest['files'][dst]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'mode':0o644}
 generated['MANIFEST.json']=blob(manifest)
 allowed=set(files)|set(generated)
 for n in allowed:
  need(not n.endswith(('.chd','.pst','.mcd','.cue','.iso','.o','.a','.cpp','.c')),'forbidden payload '+n)
  need(not n.endswith('.bin')or n==ROOT+'/bios/openbios.bin','forbidden binary input')
  need(not any(n.startswith(ROOT+'/'+d+'/')for d in ('saves','cache','logs','gamedata')),'user data member')
 out.mkdir();stage=out/'stage';stage.mkdir()
 for dst,row in files.items():
  p=stage/dst;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(row['path'],p);p.chmod(row['mode'])
 for dst,b in generated.items():p=stage/dst;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 for n in ('gamedata','saves','cache','logs'):(stage/ROOT/n).mkdir(exist_ok=True)
 archive=out/NAME
 with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
  for p in sorted(stage.rglob('*')):z.write(p,p.relative_to(stage).as_posix())
 with zipfile.ZipFile(archive)as z:
  need(z.testzip()is None,'CRC');need(len(z.namelist())==len(set(z.namelist())),'duplicate ZIP path')
  need({x.filename for x in z.infolist()if not x.is_dir()}==allowed,'member allowlist')
  for n in allowed:need(z.read(n)==(stage/n).read_bytes(),'ZIP full-byte mismatch')
 need(all(sha(Path(p))==h for p,h in before.items()),'input changed during packaging')
 result={'schema':'srw3-v25-portmaster-package-result-v1','archive':str(archive.relative_to(R)),'bytes':archive.stat().st_size,'sha256':sha(archive),'file_count':len(allowed),'source_commit':a.source_commit,'owner_binary_sha256':bh,'all_input_hashes_unchanged':True,'archive_all_bytes_crc_verified':True,'uploaded':False,'runtime_executed_by_packager':False}
 (out/'PACKAGE_RESULT.json').write_bytes(blob(result));need(read(out/'PACKAGE_RESULT.json')==result,'receipt readback');print(json.dumps(result))
if __name__=='__main__':main()
