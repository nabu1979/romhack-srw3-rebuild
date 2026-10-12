#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fixed-input bounded natural opening probe. Raw products stay in fresh private dirs."""
import argparse, hashlib, json, os, re, resource, shutil, subprocess, time
from pathlib import Path
from contract import *
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent

def file_sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def fresh_output(path, inputs):
    path=Path(path);resolved=path.resolve()
    require(resolved.parent == (HERE/'private').resolve(), 'Output must be a direct private child')
    require(not os.path.lexists(path), 'Output exists or is a symlink')
    for p in inputs:
        p=Path(p).resolve(strict=True)
        require(resolved != p and resolved not in p.parents, 'Output aliases protected input')
    return resolved

def lua(value):
    if value is None:return 'nil'
    if type(value) is bool:return str(value).lower()
    if type(value) in (int,float):return str(value)
    if isinstance(value,str):return json.dumps(value)
    if isinstance(value,list):return '{'+','.join(map(lua,value))+'}'
    if isinstance(value,dict):return '{'+','.join('['+lua(k)+']='+lua(v) for k,v in value.items())+'}'
    raise TypeError(type(value))

def run(label, mode, snapshot=None, button=None, press=30, release=45, frames=12000, timeout=480, action_basis="frame"):
    require(mode in ('bootstrap','original','candidate'), 'Mode')
    require(action_basis in ('frame','tick'), 'Action basis')
    require(mode!='bootstrap' or action_basis=='frame', 'Bootstrap uses Vsync frame inputs')
    require(1 <= frames <= 18000 and 1 <= timeout <= 600, 'Execution bounds')
    require(button in (None,'START','CIRCLE','CROSS','SQUARE'), 'Bounded buttons only')
    require(type(press) is int and type(release) is int and 1<=press<release<=frames, 'Input bounds')
    require(label and all(c.isalnum() or c in '-_' for c in label), 'Unsafe label')
    app=ROOT/'private/tools/redux/squashfs-root/AppRun'
    bios=ROOT/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin'
    inputs={'exe':ROOT/'private/inputs/ps1-extracted/boot.exe', 'sce':ROOT/'private/inputs/ps1-extracted/3_SCE.BIN',
      'disc':ROOT/'private/inputs/disc/srw3.bin','cue':ROOT/'private/inputs/disc/srw3.cue',
      'bios':bios,'app':app,'observer':HERE/'observe.lua','runner':Path(__file__),'contract':HERE/'contract.py',
      'card1':ROOT/'battle-handoff/private/replay/run01/new-card1.mcd',
      'card2':ROOT/'battle-handoff/private/replay/run01/new-card2.mcd'}
    if snapshot:inputs['snapshot']=Path(snapshot).resolve(strict=True)
    require(mode=='bootstrap' or snapshot is not None, 'A/B requires the same natural snapshot')
    for path in inputs.values():require(Path(path).is_file(),'Regular input required')
    refs=re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$',inputs['cue'].read_text(),re.I|re.M)
    require(refs and all((inputs['cue'].parent/ref).resolve()==inputs['disc'].resolve() for ref in refs),'CUE must reference only established BIN')
    before={k:file_sha(v) for k,v in inputs.items()}
    require(before['cue']=='461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0','Fixed CUE hash')
    for k,v in [('exe',EXE_SHA),('sce',SCE_SHA),('disc',DISC_SHA),('bios',BIOS_SHA),('app',APP_SHA)]:
        require(before[k]==v, 'Input hash: '+k)
    version=json.loads((app.parent/'usr/share/pcsx-redux/resources/version.json').read_text())
    require(version['changeset']=='9272f4405b38affe1cf0a866691f43e628cb4a99','Fixed Redux commit')
    exe=inputs['exe'].read_bytes();sce=inputs['sce'].read_bytes();validate(exe,sce)
    work=fresh_output(HERE/'private'/label,inputs.values());work.mkdir()
    for n in (1,2):shutil.copyfile(inputs['card'+str(n)],work/('card'+str(n)+'.mcd'))
    actions=[]
    if mode=='bootstrap':
        actions=[{'frame':f,'button':b,'down':d} for f,b,d in [(3900,'START',True),(3930,'START',False),(4500,'START',True),(4530,'START',False),(5400,'CIRCLE',True),(5430,'CIRCLE',False)]]
    elif button:actions=[{'frame':press,'button':button,'down':True},{'frame':release,'button':button,'down':False}]
    cfg={'mode':mode,'frames':frames,'actions':actions,'action_basis':action_basis,'gates':GATES,'expected':list(sce[BEGIN:END]),
         'base':BASE,'begin':BEGIN,'patch':[list(p) for p in PATCH]}
    if snapshot:cfg['snapshot']=str(inputs['snapshot'])
    (work/'config.lua').write_text('return '+lua(cfg)+'\n')
    env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_TELOP_ROOT=str(work),MALLOC_ARENA_MAX='2')
    command=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(bios),'-iso',str(inputs['cue']),'-exec','dofile('+json.dumps(str(HERE/'observe.lua'))+')','-run']
    def limits():
        os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
    started=time.monotonic();rc=None;timed=False
    try:
        with (work/'runtime.log').open('xb') as log:
            proc=subprocess.Popen(command,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
            try:rc=proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed=True;proc.terminate()
                try:rc=proc.wait(timeout=3)
                except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
            finally:proc.stdin.close()
    finally:
        after={k:file_sha(v) for k,v in inputs.items()}
        result={'label':label,'mode':mode,'returncode':rc,'timed_out':timed,'wall_seconds':time.monotonic()-started,'input_sha256':before,'inputs_unchanged':before==after,'actions':actions,'action_basis':action_basis,'frames_bound':frames,'redux_commit':version['changeset'],'output_sha256':{p.name:file_sha(p) for p in work.iterdir() if p.is_file() and p.name not in ('runtime.log','config.lua')}}
        (work/'run.json').write_text(json.dumps(result,indent=2)+'\n')
        require(before==after,'Protected input changed')
    print(json.dumps({k:v for k,v in result.items() if k not in ('input_sha256','output_sha256')},indent=2),flush=True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--mode',choices=['bootstrap','original','candidate'],required=True);p.add_argument('--snapshot');p.add_argument('--button');p.add_argument('--press',type=int,default=30);p.add_argument('--release',type=int,default=45);p.add_argument('--frames',type=int,default=12000);p.add_argument('--timeout',type=int,default=480);p.add_argument('--action-basis',choices=['frame','tick'],default='frame')
    a=p.parse_args();r=run(**vars(a));raise SystemExit(0 if r['returncode']==0 and not r['timed_out'] else 1)
