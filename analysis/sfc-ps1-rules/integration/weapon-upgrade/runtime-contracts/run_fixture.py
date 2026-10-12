# SPDX-License-Identifier: MIT
"""Run only the isolated private weapon-contract fixture with already-installed Redux/OpenBIOS."""
import argparse
import json
import os
import resource
import subprocess
import time
from pathlib import Path
from build_fixture import reject_aliases, require, sha

def run(workdir,redux_root):
    root,app=Path(workdir).resolve(),Path(redux_root).resolve()
    inputs=[root/n for n in ('probe.exe','probe-manifest.json','probe-cases.lua')]
    outputs=[root/n for n in ('observed.json','run.json','runtime.log')]
    reject_aliases(inputs,outputs)
    require(not any(p.exists() or p.is_symlink() for p in outputs), 'Use a fresh fixture output directory')
    require(all(p.is_file() and not p.is_symlink() for p in inputs),'Complete regular fixture inputs required')
    manifest=json.loads(inputs[1].read_text());require(sha(inputs[0].read_bytes())==manifest['fixture_sha256'],'Fixture hash mismatch')
    runtime=root/'runtime';require(not runtime.exists() and not runtime.is_symlink(), 'Runtime directory must be fresh');runtime.mkdir()
    script=Path(__file__).resolve().parent/'observe.lua'
    require(sha(script.read_bytes())==manifest['observe_sha256'],'Observer changed after build')
    require(sha(Path(__file__).read_bytes())==manifest['runner_sha256'],'Runner changed after build')
    env=os.environ.copy();env.update(WEAPON_CONTRACT_ROOT=str(root),HOME=str(root/'home'),MALLOC_ARENA_MAX='2')
    args=[str(app/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-noupdate','-softgpu','-portable',str(runtime),
          '-bios',str(app/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec',f'dofile({json.dumps(str(script))})','-exe',str(root/'probe.exe'),'-run']
    def limits():
        os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
    start=time.monotonic();timeout=False
    with (root/'runtime.log').open('x') as log:
        child=subprocess.Popen(args,env=env,cwd=runtime,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
        try:rc=child.wait(timeout=60)
        except subprocess.TimeoutExpired:timeout=True;child.kill();rc=child.wait()
        finally:child.stdin.close()
    metrics=dict(returncode=rc,timed_out=timeout,wall_seconds=time.monotonic()-start,max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        interpreter=True,retail_bios_used=False,game_save_or_disc_loaded=False,openbios_sha256=sha((app/'usr/share/pcsx-redux/resources/openbios.bin').read_bytes()))
    with (root/'run.json').open('x') as f:f.write(json.dumps(metrics,indent=2)+'\n')
    require(rc==0 and not timeout and (root/'observed.json').is_file(),'Emulator did not complete successfully; inspect private runtime log')
    require(sha(inputs[0].read_bytes())==manifest['fixture_sha256'],'Fixture changed during run')
    return metrics

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workdir',required=True,type=Path);p.add_argument('--redux-root',required=True,type=Path)
    a=p.parse_args();print(json.dumps(run(a.workdir,a.redux_root),indent=2))
