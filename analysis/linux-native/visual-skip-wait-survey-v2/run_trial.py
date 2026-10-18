#!/usr/bin/env python3
"""Reuse the frozen one-exchange ordinary-control harness, adding no command."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=HERE.parent/'owned-visual-integration-v1/run_trial.py'
if hashlib.sha256(OLD.read_bytes()).hexdigest()!='5f6285a4d7d58a9b7724f6cec639b25359249fec359621785873b520f0dadc80':raise ValueError('unapproved harness')
if '--square' not in sys.argv:raise ValueError('this survey is one Square trial')
spec=importlib.util.spec_from_file_location('ordinary_trial',OLD);trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)
trial.BINARY_SHA='1298ef8cf0dc8e07d74c1674c04008c72eeb373f169dc9811b75291bc84cdcf2'
os.environ['PSX_SRW_VISUAL_WAIT_SURVEY']='1'
trial.main()
run=Path(sys.argv[sys.argv.index('--run')+1]);p=run/'result.json';result=json.loads(p.read_text())
rows=re.findall(r'^\[srw-visual-wait-survey2\] valid=(\d+) normal_end=(\d+) cd_retry_a=(\d+) cd_retry_b=(\d+) cd_retry_c=(\d+) dma_retry=(\d+) gpu_timeout=(\d+)$',(run/'runtime.log').read_text(errors='replace'),re.M)
result['survey_rows']=[dict(zip(['valid','normal_end','cd_retry_a','cd_retry_b','cd_retry_c','dma_retry','gpu_timeout'],map(int,r))) for r in rows]
result['success']=result['success'] and len(rows)==1 and rows[0][:2]==('1','1')
p.write_text(json.dumps(result,indent=2)+'\n');print('survey',result['survey_rows'],flush=True)
if not result['success']:raise SystemExit(1)
