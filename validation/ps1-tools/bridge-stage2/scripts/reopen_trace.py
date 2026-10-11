# SPDX-License-Identifier: MIT
import os,pathlib,resource,subprocess,time,json
R=pathlib.Path(__file__).resolve().parents[1];G=pathlib.Path(os.environ['GHIDRA_HOME']).resolve();J=pathlib.Path(os.environ['JAVA_HOME']).resolve()
env={**os.environ,'JAVA_HOME':str(J),'HOME':str(R/'runtime/home'),'XDG_CONFIG_HOME':str(R/'runtime/config'),'XDG_CACHE_HOME':str(R/'runtime/cache'),'GHIDRA_HEADLESS_MAXMEM':'384m','JAVA_TOOL_OPTIONS':f'-Xmx384m -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=64m -XX:ActiveProcessorCount=1 -Duser.home={R}/runtime/home','MALLOC_ARENA_MAX':'2'}
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
if (R/'results/saved-trace-validation.json').exists():raise RuntimeError('Archive prior saved-trace validation before reopening; stale PASS must not be reused.')
start=time.monotonic()
with open(R/'logs/reopen-ghidra.log','w') as log:
 r=subprocess.run([str(G/'support/analyzeHeadless'),str(R/'projects'),'BridgeLive','-scriptPath',str(R/'scripts'),'-preScript','VerifySavedTrace.java',str(R)],env=env,cwd=R/'runtime',stdout=log,stderr=subprocess.STDOUT,timeout=50,preexec_fn=limits)
if not (R/'results/saved-trace-validation.json').exists():raise RuntimeError('Ghidra produced no fresh saved-trace validation result; inspect its log.')
validation=json.loads((R/'results/saved-trace-validation.json').read_text())
readback=json.loads((R/'results/trace-readback.json').read_text())
assert validation['pass'] and validation['trace_path']==readback['trace_path'], 'Saved trace validation mismatch'
result={'returncode':r.returncode,'wall_seconds':time.monotonic()-start,'max_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
(R/'results/reopen-metrics.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
