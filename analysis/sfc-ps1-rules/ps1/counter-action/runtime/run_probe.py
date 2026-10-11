# SPDX-License-Identifier: MIT
import argparse,json,os,pathlib,resource,subprocess,time
p=argparse.ArgumentParser();p.add_argument('--redux-root',required=True,type=pathlib.Path);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parent;app=a.redux_root.resolve()
for name in ['results','private/runtime']:(root/name).mkdir(parents=True,exist_ok=True)
if (root/'results/runtime.json').exists():raise SystemExit('Archive old runtime results before rerunning')
env=os.environ.copy();env.update(PS1_HELPER_PROBE_ROOT=str(root),HOME=str(root/'private/home'),MALLOC_ARENA_MAX='2')
args=[str(app/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-noupdate','-softgpu','-portable',str(root/'private/runtime'),'-bios',str(app/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec',f"dofile('{root}/observe_probe.lua')",'-exe',str(root/'private/probe.exe'),'-run']
def limits():
 os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
t=time.monotonic();timeout=False
with (root/'private/runtime.log').open('w') as log:
 child=subprocess.Popen(args,env=env,cwd=root/'private/runtime',stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
 try:rc=child.wait(timeout=60)
 except subprocess.TimeoutExpired:timeout=True;child.kill();rc=child.wait()
 finally:child.stdin.close()
metrics=dict(returncode=rc,timed_out=timeout,wall_seconds=time.monotonic()-t,max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,original_file_modified=False,retail_bios_used=False)
(root/'results/run.json').write_text(json.dumps(metrics,indent=2)+'\n');print(json.dumps(metrics,indent=2))
if rc or timeout:raise SystemExit(1)
result=json.loads((root/'results/runtime.json').read_text());assert result['all_pass'] and len(result['cases'])==96 and len(result['hit_tail_cases'])==128
