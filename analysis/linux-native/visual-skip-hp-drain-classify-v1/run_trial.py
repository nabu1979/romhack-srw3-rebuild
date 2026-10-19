#!/usr/bin/env python3
"""Run the same approved normal-control Square fixture with fixed categories."""
from pathlib import Path
import hashlib,json,os,re,sys,types
H=Path(__file__).resolve().parent;R=H.parents[1]
OLD=R/'public/visual-skip-hp-drain-v1/run_trial.py'
OLD_SHA='ae40d28b84ff3c56578b43df7bc9cd91ec69bb538b1b7438030d5f83d4e1c039'
BINARY_SHA='83e20ba58d07b85e4b63cb760c108386ad01c063f38fcb5ccb8b0a4788fc13dc'
def main():
 if '--square'not in sys.argv or '--drain-off'in sys.argv:raise ValueError('fixed Square classification trial only')
 os.environ['PSX_SRW_SEMANTIC_HP_CLASSIFY']='1'
 s=OLD.read_text()
 if hashlib.sha256(s.encode()).hexdigest()!=OLD_SHA:raise ValueError('frozen harness identity')
 if s.count('srw-hp-drain-')!=1:raise ValueError('single storage guard prefix')
 s=s.replace('srw-hp-drain-','srw-hp-classify-')
 module=types.ModuleType('hp_classify_trial');module.__file__=str(OLD);exec(compile(s,str(OLD),'exec'),module.__dict__);module.BINARY_SHA=BINARY_SHA
 run=Path(sys.argv[sys.argv.index('--run')+1]);error=None
 try:module.main()
 except SystemExit as e:error=e
 p=run/'result.json'
 if not p.exists():
  if error:raise error
  raise RuntimeError('missing original result')
 r=json.loads(p.read_text());log=(run/'runtime.log').read_text(errors='replace')
 rows=[list(map(int,x))for x in re.findall(r'^\[srw-hp-classify\] context=(\d+) queue=(\d+) publication=(\d+) display=(\d+) accepted=(\d+) host_unavailable=(\d+)$',log,re.M)]
 bounded=len(rows)==1 and sum(rows[0][:5])<=2 and rows[0][5]<=1
 functional=r['exit_code']==0 and r['scope']==[1,1,0]and r['publications']==[[0,3,325],[1,2,357]]and r['commit_completions']==1 and r['semantic_lifecycle_pass']and r['pending_observed']and r['resumed_present']['seq']==2 and all(r[k]for k in ['source_state_unchanged','source_binary_unchanged','source_fixture_unchanged'])
 # Keep success exactly as the original 40/two-side harness judged it.
 r.update(classification_rows=rows,classification_payload_bounded=bounded,original_feature_harness_success=r['success'],battle_result_cleanup_presentation_pass=functional,new_guest_logging=False,classification_clock_reads=0)
 p.write_text(json.dumps(r,indent=2)+'\n')
 print('classification-result',json.dumps({'bounded':bounded,'functional_pass':functional,'original_feature_harness_success':r['success'],'drain':r['hp_drain_rows'],'categories':rows,'exit_code':r['exit_code']}),flush=True)
 if not bounded or not functional:raise SystemExit(1)
if __name__=='__main__':main()
