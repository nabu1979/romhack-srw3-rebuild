# SPDX-License-Identifier: MIT
"""Bounded existing-tool execution, no network and no install."""
import hashlib, json, os, pathlib, resource, subprocess, time
root=pathlib.Path(__file__).resolve().parent
gh=pathlib.Path(os.environ['GHIDRA_HOME'])
jdk=pathlib.Path(os.environ['JAVA_HOME'])
for d in ('fixtures','evidence','home','config','cache','data','projects'):(root/d).mkdir(exist_ok=True)
(root/'fixtures/blank.bin').write_bytes(bytes(4096))
env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),XDG_CACHE_HOME=str(root/'cache'),XDG_DATA_HOME=str(root/'data'),JAVA_HOME=str(jdk),GHIDRA_HEADLESS_MAXMEM='384m',JAVA_TOOL_OPTIONS=f'-Xmx384m -XX:ReservedCodeCacheSize=32m -XX:CompressedClassSpaceSize=64m -XX:ActiveProcessorCount=1 -Duser.home={root}/home')
args=[str(gh/'support/analyzeHeadless'),str(root/'projects'),'mips_probe','-import',str(root/'fixtures/blank.bin'),'-loader','BinaryLoader','-loader-baseAddr','0x80010000','-processor','MIPS:LE:32:default','-noanalysis','-scriptPath',str(root/'scripts'),'-postScript','MipsProbe.java',str(root/'evidence/mips-probe.json'),'-deleteProject']
def limits():
    os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
start=time.monotonic();timedout=False
with (root/'evidence/mips-probe.log').open('w') as log:
    try:r=subprocess.run(args,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=90,preexec_fn=limits)
    except subprocess.TimeoutExpired:timedout=True;r=None
metrics=dict(argv=args,returncode=r.returncode if r else None,timed_out=timedout,wall_seconds=time.monotonic()-start,max_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,limits=dict(cores=1,nice=10,address_space_bytes=2*1024**3,wall_seconds=90,runtime_network='not used'))
(root/'evidence/run.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
