#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded RAM-only frame experiment. Fresh output, original disc, disposable cards."""
import argparse, hashlib, json, os, resource, shutil, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def need(v,s):
 if not v:raise ValueError(s)
def fresh(p,inputs):
 p=Path(p);r=p.resolve()
 need(not os.path.lexists(p),'Output must be new')
 for s in inputs:need(r!=s.resolve() and r not in s.resolve().parents,'Output/input alias')
 p.mkdir();return r
def run(mode,label,timeout=540):
 need(mode in ('baseline','candidate'),'Mode');need(label and all(x.isalnum() or x in '-_' for x in label),'Label')
 need(1<=timeout<=600,'Timeout bound')
 app=ROOT/'private/tools/redux/squashfs-root/AppRun'
 art=ROOT/'frames/asset-capacity/private/generated-normal'
 inputs={'app':app,'bios':app.parent/'usr/share/pcsx-redux/resources/openbios.bin','cue':ROOT/'private/inputs/disc/srw3.cue','disc':ROOT/'private/inputs/disc/srw3.bin','exe':ROOT/'private/inputs/ps1-extracted/boot.exe','card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd','card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd','original_atlas':art/'original_atlas.decoded','candidate_atlas':art/'replace_bank7_atlas.decoded','original_map':art/'original_map.decoded','candidate_map':art/'remap_bank7_map.decoded','observer':HERE/'observe_runtime.lua','runner':Path(__file__)}
 expected={'app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','cue':'461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0','disc':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7','exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','original_atlas':'e674abac46766183392abf14bcd642f17f82cfa00c154e6148f881ced71c64ad','candidate_atlas':'245e757911a33e6a972b6b13c284c1de52b6d2b740bcdbd3bc4d1802e3918917','original_map':'54653b25dd1bd9eaab743d442f1403692984d6867dc65b4c887e5aea578a7f66','candidate_map':'6f021c4c6482aea444d5de2ee9ae63754998bbf62dc3b2c0b4fa632dccb06ce2','card1':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5','card2':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5'}
 before={k:sha(p) for k,p in inputs.items()}
 for k,v in expected.items():need(before[k]==v,'Input identity '+k)
 need('FILE "srw3.bin" BINARY' in inputs['cue'].read_text(),'CUE contract')
 a=inputs['original_atlas'].read_bytes();c=inputs['candidate_atlas'].read_bytes()
 need(len(a)==len(c)==17252,'Atlas length')
 allowed=set(range(228,260))|set(range(868+259*32,868+282*32))
 need(all(x==y or i in allowed for i,(x,y) in enumerate(zip(a,c))),'Asset writes outside selected slots/bank7')
 need(not any(a[868+259*32:868+282*32]),'Selected original slots not zero')
 work=fresh(HERE.parent/'private'/label,inputs.values())
 for n in (1,2):shutil.copyfile(inputs['card'+str(n)],work/('card'+str(n)+'.mcd'))
 for key in ('original_atlas','candidate_atlas','original_map','candidate_map'):shutil.copyfile(inputs[key],work/(key+'.bin'))
 (work/'config.lua').write_text('return {mode='+json.dumps(mode)+',frames=12000}\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_FRAME_RUN=str(work),MALLOC_ARENA_MAX='2')
 cmd=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(inputs['bios']),'-iso',str(inputs['cue']),'-exec','dofile('+json.dumps(str(inputs['observer']))+')','-run']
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
  result=dict(mode=mode,start='natural original-disc cold boot',returncode=rc,timed_out=timed,wall_seconds=time.monotonic()-start,input_sha256=before,inputs_unchanged=before=={k:sha(v) for k,v in inputs.items()},ram_injection=mode=='candidate',disc_patch=False,pc_or_register_writes=0,snapshot_restore=False)
  (work/'run.json').write_text(json.dumps(result,indent=2)+'\n');need(result['inputs_unchanged'],'Protected input changed')
 print(json.dumps(result,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['baseline','candidate']);p.add_argument('label');p.add_argument('--timeout',type=int,default=540);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
