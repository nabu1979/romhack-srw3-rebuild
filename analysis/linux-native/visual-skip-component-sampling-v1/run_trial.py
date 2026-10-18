#!/usr/bin/env python3
"""Frozen ordinary-control Square trial with bounded host-only sampler enabled."""
from pathlib import Path
import hashlib,importlib.util,json,os,sys
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'visual-skip-host-timing-v1/run_trial.py'
if hashlib.sha256(OLD.read_bytes()).hexdigest()!='7af11ab69b83d0c1ad18ef9f35727fb417bf4e2bb72c2e6cc14f829686120d53':raise ValueError('host timing harness identity')
s=importlib.util.spec_from_file_location('host_trial',OLD);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.BINARY_SHA='f37b80513b7a2a629f0b6b6db351c09464ed5a159ef876695cda98d68d4528d5'
os.environ['PSX_SRW_COMPONENT_SAMPLING']='1'
m.main()
run=Path(sys.argv[sys.argv.index('--run')+1]);rows=[line.removeprefix('[srw-component-sampling] ') for line in (run/'runtime.log').read_text().splitlines() if line.startswith('[srw-component-sampling] ')]
if len(rows)!=1:raise ValueError('one fixed terminal sampling summary required')
summary=json.loads(rows[0]);categories=['sw_draw','fallback_route','mmio_sync','static_validation']
if set(summary)!={'normal_end','valid','scope_cpu_ns','clock_calls',*categories}:raise ValueError('fixed summary schema')
if summary['normal_end']!=1 or not 2<=summary['clock_calls']<=32770:raise ValueError('lifecycle/clock bound')
for name in categories:
 r=summary[name]
 if set(r)!={'calls','selected','completed','incomplete','sample_cpu_ns','sample_max_ns','truncated','errors','valid'}:raise ValueError('fixed category schema')
 if any(type(v) is not int or v<0 for v in r.values()) or r['selected']>4096 or r['selected']!=r['completed']+r['incomplete']:raise ValueError('bounded category counts')
p=run/'result.json';result=json.loads(p.read_text());result['component_sampling']=summary
result['sampling_scope_completed']=True
result['sampling_attribution_clean']=summary['valid']==1 and all(summary[n]['valid']==1 and summary[n]['incomplete']==summary[n]['errors']==summary[n]['truncated']==0 for n in categories)
p.write_text(json.dumps(result,indent=2)+'\n');print('host sampling',json.dumps(summary),flush=True)
