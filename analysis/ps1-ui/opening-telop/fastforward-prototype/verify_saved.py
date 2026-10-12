# SPDX-License-Identifier: MIT
"""Public-allowlist-only integrity and saved-evidence consistency verification.
This cannot regenerate private runtime traces and does not claim to do so.
"""
import hashlib,json
from pathlib import Path
from contract import require,sha
HERE=Path(__file__).resolve().parent
EXPECTED_RUNS={'baseline-r1-held','candidate-natural','candidate-r1-held','candidate-r1-toggle','baseline-start-conflict','candidate-start-conflict','baseline-circle-conflict','candidate-circle-conflict'}
def verify_evidence(r):
 require(r['schema']==1 and r['status']=='PASS WITH LIMITS','Unexpected saved schema/status')
 require(r['run_count']==8 and set(r['runs'])==EXPECTED_RUNS,'Run coverage')
 require(r['comparison_count']==5 and set(r['comparisons'])=={'natural','held','toggle','start','circle'},'Comparison coverage')
 required={'all_five_comparisons_pass','r1_game_mask_8_observed','only_thread15_pressed_mask_0820_consumed','hold_release_returns_one_update','each_run_single_cleanup_chain','original_inputs_unchanged'}
 require(set(r['checks'])==required and all(v is True for v in r['checks'].values()),'Required final checks missing/false')
 for name,row in r['comparisons'].items():
  need={'same_fixed_inputs','same_bgm_api','same_sound_commands','same_final_bgm'}
  if name in ('natural','held','toggle'):need|={'expected_callback_timing','all_logical_visual_states_equal','all_logical_object_states_equal','all_subvm_invocations_equal','same_signal_logical_positions','same_rendered_object_shape_change_order'}
  else:need|={'baseline_skip_64_logical_updates','candidate_skip_64_logical_updates','pre_skip_common_logical_states_equal'}
  require(row['passed']is True and need<=set(row['checks']) and all(v is True for v in row['checks'].values()),'Comparison checks incomplete/false')
 base=r['runs']['baseline-r1-held'];normal=r['runs']['candidate-natural']
 for name in ('baseline-r1-held','candidate-natural','candidate-r1-held','candidate-r1-toggle'):require(r['runs'][name]['signal_pairs']==[[119,1],[1559,2],[2399,3],[3059,4],[4319,5],[5495,7]],'Natural signal sequence mismatch')
 require(base['callbacks']==base['logical_updates']==normal['callbacks']==normal['logical_updates']==5495,'Normal progression bound')
 for name,row in r['runs'].items():
  require(row['mode']==name.split('-',1)[0],'Saved run role')
  require(row['label']==name and row['single_cleanup_chain']is True and row['inputs_unchanged']is True,'Run integrity')
  require(row['renderer_calls']==row['callbacks'] and row['callbacks']<=row['logical_updates']<=2*row['callbacks'],'Per-callback update/render bound')
  require(row['extra_updates']==row['logical_updates']-row['callbacks'],'Extra-update accounting')
  require(row['final_frame']>=row['cleanup_frame']+600,'Post-cleanup coverage')
  require(row['signal_pairs'][-1][1]==7 and sum(x[1]==7 for x in row['signal_pairs'])==1,'Single terminal signal')
  if row['mode']=='baseline' or row['case']=='natural':require(row['extra_updates']==0,'Unexpected acceleration')
  else:require(row['extra_updates']>0,'Missing requested acceleration')
 for name in ('candidate-r1-held','candidate-r1-toggle'):
  row=r['runs'][name];require(row['logical_updates']==5495 and row['callbacks']<5495,'No natural speedup')
  for k in ('logical_state_sequence_sha256','object_state_sequence_sha256','flow_sequence_sha256','rendered_object_shape_changes_sha256'):require(row[k]==base[k],'Saved natural progression hash mismatch')
 samples=r['body_display_evidence']['samples'];require([x['shape']for x in samples]==list(range(53,58)),'Body-block coverage')
 for row in samples:
  x,y,w,h=row['rectangle'];require(row['flags']==0 and row['scale']==[4096,4096]and 0<w<=256 and h>0 and 0<=x<x+w<=320 and 0<=y<y+h<=232,'Body geometry contract')
  require(row['draw_frame_counter']+1==row['capture_vsync'] and len(row['capture_pixel_sha256'])==64,'Body capture contract')
 require(r['limits'] and any('Debugger' in x for x in r['limits']),'Missing prototype limitations')
 return True

def verify(root=HERE):
 r=json.loads((root/'results/runtime-validation.json').read_text());verify_evidence(r)
 for name,h in r['source_sha256'].items():require(Path(name).name==name and sha((root/name).read_bytes())==h,'Recorded source missing/changed')
 for row in r['runs'].values():
  for role,name in [('observer','observe.lua'),('runner','run_probe.py'),('contract','contract.py')]:require(row['source_sha256'][role]==sha((root/name).read_bytes()),'Run source mismatch')
 m=json.loads((root/'publication_manifest.json').read_text());paths=set()
 for row in m['files']:
  p=Path(row['path']);require(not p.is_absolute()and'..'not in p.parts and'private'not in p.parts,'Unsafe public path');require(str(p)not in paths,'Duplicate public path');paths.add(str(p))
  f=root/p;require(f.is_file()and not f.is_symlink()and f.stat().st_size==row['bytes']and sha(f.read_bytes())==row['sha256'],'Public file integrity')
 require('results/runtime-validation.json'in paths and {'observe.lua','run_probe.py','contract.py','analyze.py','policy.py','finalize.py','verify_saved.py'}<=paths,'Incomplete publication allowlist')
 sums=json.loads((root/'SHA256SUMS.json').read_text())
 require(set(sums)==paths|{'publication_manifest.json'},'Hash-list coverage')
 for name,h in sums.items():require(sha((root/name).read_bytes())==h,'Checksum mismatch')
 return {'status':'PASS','public_files':len(paths),'runtime_reexecuted':False,'private_data_required':False}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
