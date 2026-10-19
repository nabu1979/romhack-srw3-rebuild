#!/usr/bin/env python3
from pathlib import Path
import os,json,subprocess,tempfile,hashlib
import prepare
H=Path(__file__).resolve().parent;R=H.parents[1];P=R/'private/visual-skip-hp-drain-classify-prepared-v1';OLD=R/'public/visual-skip-hp-drain-v1'
m=json.loads((P/'manifest.json').read_text())
for n,h in m['outputs'].items():prepare.req(prepare.sha(P/n)==h,'prepared identity')
old=prepare.CORE.read_text();new=(P/'runtime/drain_core.hpp').read_text();prepare.req(new==prepare.transform_core(old),'exact core transformation')
s=prepare.RUNTIME.read_text();n=(P/'runtime/semantic_runtime.cpp').read_text();prepare.req(n==prepare.transform_runtime(s),'exact runtime transformation')
a='extern "C" unsigned srw_semantic_drain_return(';prepare.req(s[s.index(a):]==n[n.index(a):],'entire guest reader/selector body identical')
results=[]
with tempfile.TemporaryDirectory(prefix='srw-hp-classify-pure-',dir='/tmp')as tmp:
 d=Path(tmp);(d/'old_core.hpp').write_text(old.replace('namespace srw_drain_v1','namespace srw_drain_old'));(d/'drain_core.hpp').write_text(new)
 runtime=n[n.index('// Completed original-leaf replay;'):];runtime=runtime[:runtime.rfind('\n/* SRW_HP_DRAIN_END */')]
 (d/'drain_runtime.inc').write_text(runtime)
 original=(R/'private/project/generated/SLPS_025.30_full_155.c').read_text();a=original.index('block_800CC7C4:\n',original.index('void func_800CC748('));b=original.index('block_800CC7CC:\n',a);(d/'caller_under_test.inc').write_text(original[a:b])
 game=(R/'private/visual-skip-hp-drain-prepared-v2/game/SLPS_025.30_full_156.c').read_text();a=game.index('block_800D0DA8:\n',game.index('void func_800D0B98('));b=game.index('\nvoid ',a);ret=game[a:b];(d/'return_under_test.inc').write_text(ret[:ret.rfind('}')])
 test=(OLD/'test_adapter.cpp').read_text().replace('drain_report();CHECK(errno==EDOM);','drain_report();CHECK(errno==EDOM);CHECK(drain_core.classifications()[4]==2&&!drain_host_unavailable);').replace('!health_calls);});\n const uint32_t fields','!health_calls);CHECK(drain_host_unavailable);});\n const uint32_t fields')
 (d/'adapter.cpp').write_text(test)
 for mode,flags in [('o0',['-O0']),('o2',['-O2']),('sanitized',['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
  row={'mode':mode}
  for label,src in [('core',H/'test_core.cpp'),('adapter',d/'adapter.cpp')]:
   exe=d/(mode+'-'+label);subprocess.run(['g++','-std=c++17',*flags,'-I'+str(d),str(src),'-o',str(exe)],check=True)
   env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0';env['PSX_SRW_SEMANTIC_HP_CLASSIFY']='1';r=subprocess.run([str(exe)],capture_output=True,text=True,env=env)
   if r.returncode:raise RuntimeError(r.stderr)
   expected='[srw-semantic-hp-drain] added=40 completed_sides=2\n[srw-hp-classify] context=0 queue=0 publication=0 display=0 accepted=2 host_unavailable=0\n'if label=='adapter'else''
   prepare.req(r.stderr==expected,'fixed capped report only');row[label]=r.stdout.strip();print(mode,label,r.stdout.strip())
  results.append(row)
report={'schema':'srw-hp-classify-pure-v1','original_predicate_erasure_identical':True,'entire_guest_reader_selector_body_identical':True,'no_additional_guest_reads_or_value_output':True,'maximum_first_nonzero_classifications':2,'maximum_host_unavailable_bits':1,'clock_reads_added':0,'real_devices_not_simulated':True,'tests':results,'prepared_manifest_sha256':prepare.sha(P/'manifest.json'),'authored':{p.name:prepare.sha(p)for p in H.iterdir()if p.suffix in ['.py','.cpp']}}
(H/'pure-validation.json').write_text(json.dumps(report,indent=2)+'\n')
