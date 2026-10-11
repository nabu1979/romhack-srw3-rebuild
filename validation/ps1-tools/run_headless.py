# SPDX-License-Identifier: MIT
"""Bounded headless runner for approved, already installed tools."""
import json, os, pathlib, resource, subprocess, sys, time
root=pathlib.Path(__file__).resolve().parent
gh=pathlib.Path(os.environ['GHIDRA_HOME'])
jdk=pathlib.Path(os.environ['JAVA_HOME'])
tag=sys.argv[1]
env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),XDG_CACHE_HOME=str(root/'cache'),XDG_DATA_HOME=str(root/'data'),JAVA_HOME=str(jdk),GHIDRA_HEADLESS_MAXMEM='384m',JAVA_TOOL_OPTIONS=f'-Xmx384m -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=64m -XX:ActiveProcessorCount=1 -Duser.home={root}/home')
env['MALLOC_ARENA_MAX']='2'
args=[str(gh/'support/analyzeHeadless'),str(root/'projects'),tag,*sys.argv[2:]]
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
start=time.monotonic();timedout=False
with (root/f'evidence/{tag}.log').open('w') as log:
 try:r=subprocess.run(args,env=env,cwd=root/'evidence',stdout=log,stderr=subprocess.STDOUT,timeout=90,preexec_fn=limits)
 except subprocess.TimeoutExpired:timedout=True;r=None
metrics=dict(argv=args,returncode=r.returncode if r else None,timed_out=timedout,wall_seconds=time.monotonic()-start,max_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
(root/f'evidence/{tag}-run.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
