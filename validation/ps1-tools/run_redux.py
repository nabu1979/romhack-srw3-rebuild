# SPDX-License-Identifier: MIT
import json,os,pathlib,resource,subprocess,time
root=pathlib.Path(__file__).resolve().parent
app=root/'redux/squashfs-root'
state=root/'redux/run';state.mkdir(exist_ok=True)
env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),PS1_PROBE_ROOT=str(root),MALLOC_ARENA_MAX='2')
args=[str(app/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-noupdate','-softgpu','-portable',str(state),'-bios',str(app/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec',f"dofile('{root}/scripts/redux_cpu_probe.lua')"]
args.extend(['-exe',str(root/'fixtures/cpu-delay.exe'),'-run'])
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
started=time.monotonic();timedout=False
with (root/'evidence/redux-cpu.log').open('w') as log:
 p=subprocess.Popen(args,env=env,cwd=state,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
 try: rc=p.wait(timeout=60)
 except subprocess.TimeoutExpired:p.kill();rc=p.wait();timedout=True
 finally:p.stdin.close()
metrics={'argv':args,'returncode':rc,'timed_out':timedout,'wall_seconds':time.monotonic()-started,'max_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
(root/'evidence/redux-cpu-run.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
