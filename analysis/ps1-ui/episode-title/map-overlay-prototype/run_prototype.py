#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One first-episode paired RAM experiment; fresh private output and pinned originals."""
import argparse, hashlib, json, os, resource, shutil, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SNAP_SHA='05e307abc3f75be17e2278b9c9c7280aaf2365f458ad91eaf782e50ad165dc22'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def need(v,s):
 if not v:raise ValueError(s)
def fresh(p,inputs):
 p=Path(p);r=p.resolve();need(not os.path.lexists(p),'Output must be new')
 for s in inputs:need(r!=s.resolve() and r not in s.resolve().parents,'Output/input alias')
 p.mkdir();return r
def run(mode,label,timeout=420):
 need(mode in ('baseline','candidate'),'Mode');need(label and all(x.isalnum() or x in '-_' for x in label),'Label');need(1<=timeout<=600,'Timeout')
 app=ROOT/'private/tools/redux/squashfs-root/AppRun';replay=ROOT/'battle-handoff/private/replay/run03'
 paths={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin','cue':ROOT/'private/inputs/disc/srw3.cue','disc':ROOT/'private/inputs/disc/srw3.bin','exe':ROOT/'private/inputs/ps1-extracted/boot.exe','snapshot':replay/'final.snapshot','card1':replay/'new-card1.mcd','card2':replay/'new-card2.mcd','observer':HERE/'observe_prototype.lua','runner':Path(__file__)}
 before={k:sha(p) for k,p in paths.items()}
 expected={'app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','cue':'461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0','disc':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7','exe':EXE_SHA,'snapshot':SNAP_SHA,'card1':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5','card2':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5'}
 for k,v in expected.items():need(before[k]==v,'Input identity '+k)
 need('FILE "srw3.bin" BINARY' in paths['cue'].read_text(),'CUE contract')
 work=fresh(HERE.parent/'private'/label,paths.values())
 for n in (1,2):shutil.copyfile(paths['card'+str(n)],work/('card'+str(n)+'.mcd'))
 ex=paths['exe'].read_bytes();(work/'expected-exe.payload').write_bytes(ex[2048:])
 (work/'config.lua').write_text('return {mode='+json.dumps(mode)+',snapshot='+json.dumps(str(paths['snapshot']))+',frames=6500}\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_TITLE_RUN=str(work),MALLOC_ARENA_MAX='2')
 cmd=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['cue']),'-exec','dofile('+json.dumps(str(paths['observer']))+')','-run']
 def limits():
  os.nice(10);cores=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cores[0 if mode=='baseline' else min(1,len(cores)-1)]});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();rc=None;timed=False
 try:
  with (work/'runtime.log').open('xb') as f:
   proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,preexec_fn=limits)
   try:rc=proc.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;proc.terminate()
    try:rc=proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 finally:
  after={k:sha(v) for k,v in paths.items()}
  result=dict(mode=mode,start='matched original run03 snapshot',returncode=rc,timed_out=timed,wall_seconds=time.monotonic()-start,input_sha256=before,after_sha256=after,inputs_unchanged=before==after,ram_injection=mode=='candidate',disc_patch=False,pc_or_register_writes=0,snapshot_restore=True,controller_policy='CIRCLE down at 30+80*n, up ten frames later; cleared at first map-loop setup',frame_bound=6500,stop='first 84/00 loop setup plus one VSync, or fail-closed bound')
  (work/'run.json').write_text(json.dumps(result,indent=2)+'\n');need(result['inputs_unchanged'],'Protected input changed')
 print(json.dumps(result,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['baseline','candidate']);p.add_argument('label');p.add_argument('--timeout',type=int,default=420);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
