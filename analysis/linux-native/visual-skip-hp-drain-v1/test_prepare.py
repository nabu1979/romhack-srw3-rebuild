#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess,os,tempfile
import prepare
H=Path(__file__).resolve().parent;R=H.parents[1];P=R/'private/visual-skip-hp-drain-prepared-v2'
m=json.loads((P/'manifest.json').read_text())
for n,h in m['outputs'].items():prepare.req(prepare.sha(P/n)==h,'prepared output identity')
s=(P/'runtime/semantic_runtime.cpp').read_text();prepare.req(prepare.strip(s)==(R/list(prepare.PINS)[0]).read_text(),'runtime inverse')
g=(P/'game/SLPS_025.30_full_156.c').read_text();prepare.req(prepare.strip(g.replace(prepare.NEW,prepare.OLD))==(R/list(prepare.PINS)[1]).read_text(),'shard inverse')
src=(R/'private/project/generated/SLPS_025.30_full_155.c').read_text();a=src.index('block_800CC7C4:\n',src.index('void func_800CC748('));b=src.index('block_800CC7CC:\n',a);caller=src[a:b]
a=g.index('block_800D0DA8:\n',g.index('void func_800D0B98('));b=g.index('\nvoid ',a);ret=g[a:b];ret=ret[:ret.rfind('}')]
results=[]
with tempfile.TemporaryDirectory(prefix='srw-hp-adapter-',dir='/tmp')as d:
 d=Path(d);(d/'caller_under_test.inc').write_text(caller);(d/'return_under_test.inc').write_text(ret)
 for mode,flags in [('o0',['-O0']),('o2',['-O2']),('sanitized',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
  subprocess.run(['g++','-std=c++17',*flags,'-I'+str(H),'-I'+str(d),str(H/'test_adapter.cpp'),'-o',str(d/mode)],check=True)
  env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';r=subprocess.run([str(d/mode)],capture_output=True,text=True,env=env)
  if r.returncode:raise RuntimeError(r.stderr)
  prepare.req(r.stderr=='[srw-semantic-hp-drain] added=40 completed_sides=2\n','one fixed terminal report');print(mode,r.stdout.strip());results.append({'mode':mode,'result':r.stdout.strip()})
out={'schema':'srw-hp-drain-adapter-pure-v1','original_inverse':True,'actual_authored_adapter_core_and_prepared_return_tested':True,'original_caller_jal_used':True,'host_memory_events_stubbed':True,'real_pending_irq_and_cycle_timing_not_proved':True,'tests':results,'prepared_manifest_sha256':prepare.sha(P/'manifest.json'),'authored':{p.name:prepare.sha(p)for p in H.iterdir()if p.suffix in ['.py','.hpp','.cpp','.inc']}}
(H/'pure-validation.json').write_text(json.dumps(out,indent=2)+'\n')
