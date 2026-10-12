# SPDX-License-Identifier: MIT
"""Compare newly observed native evidence to frozen original-code runs read-only."""
import argparse,importlib.util,json,os
from pathlib import Path
from contract import require,sha
import analyze
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'fastforward-prototype'
def old_module():
 spec=importlib.util.spec_from_file_location('frozen_analyze',OLD/'analyze.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
BASELINES={'natural':'baseline-r1-held','r1-held':'baseline-r1-held','r1-toggle':'baseline-r1-held','start-conflict':'baseline-start-conflict','circle-conflict':'baseline-circle-conflict'}
def compare(label):
 b=analyze.read_run(label);case=b['summary']['case'];a=old_module().read_run(BASELINES[case]);aa,bb=a['summary'],b['summary']
 checks={'same_game_snapshot_and_environment':all(a['run']['input_sha256'][k]==b['run']['input_sha256'][k]for k in ('exe','sce','disc','cue','bios','app','card1','card2','snapshot')),'same_bgm_api':aa['bgm_api']==bb['bgm_api'],'same_sound_commands':aa['sound_commands']==bb['sound_commands'],'same_final_bgm':aa['final_bgm']==bb['final_bgm'],'native_register_sp_ra_and_bound':bb['native_register_sp_ra_and_bound_verified'],'same_intro_dialog':aa['final_dialog_sha256']==bb['final_dialog_sha256']}
 if not aa['input_matches']and not bb['input_matches']:
  checks.update({'all_logical_visual_states_equal':a['states']==b['states'],'all_logical_object_states_equal':a['objects']==b['objects'],'all_subvm_invocations_equal':a['flow']==b['flow'],'same_signal_positions':aa['signal_pairs']==bb['signal_pairs'],'same_rendered_shape_change_order':a['visible_changes']==b['visible_changes'],'normal_speed_unchanged_or_requested_faster':bb['callbacks']==aa['callbacks']if case=='natural'else bb['callbacks']<aa['callbacks']})
 else:
  require(len(aa['input_matches'])==len(bb['input_matches'])==1,'One skip match required')
  prefix=min(aa['input_matches'][0]['logical'],bb['input_matches'][0]['logical'])
  checks.update({'common_prefix_visual_equal':a['states'][:prefix]==b['states'][:prefix],'common_prefix_objects_equal':a['objects'][:prefix]==b['objects'][:prefix],'common_prefix_flow_equal':[v for v in a['flow']if v[0]<=prefix]==[v for v in b['flow']if v[0]<=prefix]})
  for name,x in [('baseline',aa),('native',bb)]:checks[name+'_skip_64_updates']=x['signal_pairs'][-1][0]-x['input_matches'][0]['logical']-1==64
 result={'status':'PASS WITH LIMITS'if all(checks.values())else'FAIL','checks':checks,'baseline':aa,'native':bb,'comparison_source_sha256':sha(Path(__file__).read_bytes()),'scope':'Fixed opening/input schedule and Redux/OpenBIOS only; no all-scene, hardware, or audio-audition claim.'}
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--output',required=True);a=p.parse_args();dst=HERE/'results'/a.output;require(dst.parent.resolve()==(HERE/'results').resolve()and dst.suffix=='.json'and not os.path.lexists(dst),'Fresh numeric output required');r=compare(a.label);dst.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'status':r['status'],'checks':r['checks'],'counts':{k:r['native'][k]for k in ('callbacks','logical_updates','extra_updates','cleanup_frame')}},indent=2));raise SystemExit(r['status']=='FAIL')
