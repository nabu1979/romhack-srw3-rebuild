#!/usr/bin/env python3
"""Frozen ordinary-control harness; only fixed terminal CD outcome counts added."""
from pathlib import Path
import hashlib,importlib.util,json,re,sys
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'owned-visual-integration-v1/run_trial.py'
if hashlib.sha256(OLD.read_bytes()).hexdigest()!='5f6285a4d7d58a9b7724f6cec639b25359249fec359621785873b520f0dadc80':raise ValueError('harness identity')
spec=importlib.util.spec_from_file_location('ordinary_trial',OLD);trial=importlib.util.module_from_spec(spec);spec.loader.exec_module(trial)
trial.BINARY_SHA='bedab46e792bc7bcb96bcdd0b739daa25bb8fcf8c40b67cec416883800d1e843'
trial.main()
run=Path(sys.argv[sys.argv.index('--run')+1]);p=run/'result.json';result=json.loads(p.read_text())
rows=re.findall(r'^\[srw-visual-cd-wait\] backedges=(\d+) admissible=(\d+) planned=(\d+) applications=(\d+) refused=(\d+)$',(run/'runtime.log').read_text(errors='replace'),re.M)
result['cd_wait_rows']=[dict(zip(['backedges','admissible','planned','applications','refused'],map(int,row))) for row in rows]
result['cd_prefix_applied']=len(rows)==1 and int(rows[0][3])>0
result['cd_scope_result_valid']=result['cd_prefix_applied'] if result['square'] else not rows
result['success']=result['success'] and result['cd_scope_result_valid']
p.write_text(json.dumps(result,indent=2)+'\n');print('CD wait:',result['cd_wait_rows'],flush=True)
if not result['success']:raise SystemExit(1)
