# SPDX-License-Identifier: MIT
"""Run a bounded private fixture with an already-installed Redux and OpenBIOS."""
import argparse
import json
import os
import resource
import subprocess
import time
from pathlib import Path
from safe_outputs import reject_output_aliases

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--redux-root', required=True, type=Path)
p.add_argument('--workdir', required=True, type=Path)
a=p.parse_args(); root=a.workdir.resolve(); app=a.redux_root.resolve()
reject_output_aliases([root/'probe.exe', root/'probe-cases.lua'], [root/'observed.json', root/'run.json', root/'runtime.log'])
(root/'runtime').mkdir(parents=True,exist_ok=True)
if (root/'observed.json').exists(): raise SystemExit('Use a fresh workdir or archive existing observations before retry')
script=Path(__file__).resolve().parent/'observe_probe.lua'
env=os.environ.copy(); env.update(PS1_RESULT_OWNER_PROBE_ROOT=str(root),HOME=str(root/'home'),MALLOC_ARENA_MAX='2')
argv=[str(app/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-noupdate','-softgpu',
      '-portable',str(root/'runtime'),'-bios',str(app/'usr/share/pcsx-redux/resources/openbios.bin'),
      '-exec',f"dofile('{script}')",'-exe',str(root/'probe.exe'),'-run']
def limits():
    os.nice(10); os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
t=time.monotonic(); timeout=False
with (root/'runtime.log').open('w') as log:
    child=subprocess.Popen(argv,env=env,cwd=root/'runtime',stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
    try: rc=child.wait(timeout=60)
    except subprocess.TimeoutExpired: timeout=True; child.kill(); rc=child.wait()
    finally: child.stdin.close()
metrics=dict(returncode=rc,timed_out=timeout,wall_seconds=time.monotonic()-t,
             max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
             retail_bios_used=False,game_save_or_disc_loaded=False)
(root/'run.json').write_text(json.dumps(metrics,indent=2)+'\n'); print(json.dumps(metrics))
if rc or timeout or not (root/'observed.json').exists(): raise SystemExit(1)
