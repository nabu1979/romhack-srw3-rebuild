# SPDX-License-Identifier: MIT
import json,os,pathlib,resource,subprocess,sys,time
root=pathlib.Path(__file__).resolve().parent
case=sys.argv[1];assert case in ['rtps','nclip_positive','nclip_negative']
app=root/'redux/squashfs-root';state=root/'redux'/('run-'+case);state.mkdir(exist_ok=True)
env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),PS1_PROBE_ROOT=str(root),PS1_GTE_CASE=case,MALLOC_ARENA_MAX='2')
args=[str(app/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-noupdate','-softgpu','-portable',str(state),'-bios',str(app/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec',f"dofile('{root}/scripts/redux_gte_probe.lua')",'-exe',str(root/('fixtures/gte-rtps.exe' if case=='rtps' else 'fixtures/gte-nclip.exe')),'-run']
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
started=time.monotonic();timedout=False
with (root/f'evidence/redux-gte-{case}.log').open('w') as log:
 p=subprocess.Popen(args,env=env,cwd=state,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
 try: rc=p.wait(timeout=60)
 except subprocess.TimeoutExpired:p.kill();rc=p.wait();timedout=True
 finally:p.stdin.close()
metrics={'argv':args,'returncode':rc,'timed_out':timedout,'wall_seconds':time.monotonic()-started,'max_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
(root/f'evidence/redux-gte-{case}-run.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
