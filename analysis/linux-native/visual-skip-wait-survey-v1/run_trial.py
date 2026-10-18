#!/usr/bin/env python3
"""Reuse the frozen one-exchange ordinary-control harness, adding no command."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=HERE.parent/'owned-visual-integration-v1/run_trial.py'
if hashlib.sha256(OLD.read_bytes()).hexdigest()!='5f6285a4d7d58a9b7724f6cec639b25359249fec359621785873b520f0dadc80':raise ValueError('unapproved harness')
if '--square' not in sys.argv:raise ValueError('this survey is one Square trial')
spec=importlib.util.spec_from_file_location('ordinary_trial',OLD);trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)
trial.BINARY_SHA='2d2d8cff0d21da3a99ef5b2b7f725b7b8ba54a90e29454fbe1ff245b9a070baa'
os.environ['PSX_SRW_VISUAL_WAIT_SURVEY']='1'
trial.main()
run=Path(sys.argv[sys.argv.index('--run')+1]);p=run/'result.json';result=json.loads(p.read_text())
rows=re.findall(r'^\[srw-visual-wait-survey\] valid=(\d+) normal_end=(\d+) entry=(\d+) negative=(\d+) flag_call=(\d+) lcf_retry=(\d+) timer_retry=(\d+)$',(run/'runtime.log').read_text(errors='replace'),re.M)
result['survey_rows']=[dict(zip(['valid','normal_end','entry','negative','flag_call','lcf_retry','timer_retry'],map(int,r))) for r in rows]
result['success']=result['success'] and len(rows)==1 and rows[0][:2]==('1','1')
p.write_text(json.dumps(result,indent=2)+'\n');print('survey',result['survey_rows'],flush=True)
if not result['success']:raise SystemExit(1)
