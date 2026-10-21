#!/usr/bin/env python3
"""Run an existing private PS1 build with isolated saves and normal local controls.
New authored private utility; no additional third-party license grant.
"""
import argparse,hashlib,json,os,subprocess,sys,time,select
sys.path.insert(0,str(__import__("pathlib").Path(__file__).resolve().parents[2]/"public/recovery-build-20261019"))
from control import query
from pathlib import Path
PIN='53a057f548cd1f93f1b4d8300caaeded72f4160d'
def main():
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('run',type=Path);p.add_argument('--port',type=int,default=4459);p.add_argument('--seed-card1',type=Path,required=True);a=p.parse_args()
 root=Path(__file__).resolve().parents[2];binary=a.binary.resolve();run=a.run.absolute()
 if root not in binary.parents or not binary.is_file():raise ValueError('existing local build required')
 if run!=run.resolve() or root/'private' not in run.parents or run.exists():raise ValueError('fresh private run required')
 if not 1024<=a.port<=65535:raise ValueError('unprivileged local port required')
 seed=a.seed_card1.resolve()
 if seed!=root/'private/run145-v4-ingame-save/saves/card1.mcd':raise ValueError('only this trial-generated private card allowed')
 receipt=json.loads((seed.parents[1]/'card-after-exit.json').read_text())
 if receipt['runtime_exit']['returncode']!=0 or not receipt['ui_save_complete']:raise ValueError('save process must exit normally after UI completion')
 raw=seed.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=receipt['sha256']:raise ValueError('post-exit card hash changed')
 if len(raw)!=131072 or raw[:2]!=b'MC':raise ValueError('invalid PS1 memory-card header/size')
 states=[raw[i*128]for i in range(1,16)]
 if not any(x==0x51 for x in states)or any(x not in [0xa0,0x51,0x52,0x53,0xa1,0xa2,0xa3]for x in states):raise ValueError('card allocation not a saved trial')
 if not all(__import__('functools').reduce(lambda a,b:a^b,raw[i*128:(i+1)*128],0)==0 for i in range(16)):raise ValueError('header/directory checksum invalid')
 seed_hash=hashlib.sha256(raw).hexdigest()
 run.mkdir(parents=True);(run/'saves').mkdir()
 dest=run/'saves/card1.mcd'
 with dest.open('xb')as f:f.write(raw)
 if hashlib.sha256(dest.read_bytes()).hexdigest()!=seed_hash:raise ValueError('copy mismatch')
 (run/'seed-card.json').write_text(json.dumps({'source':str(seed.relative_to(root)),'sha256':seed_hash,'size':len(raw),'allocation':states,'copied_before_process_start':True,'pst_seeded':False})+'\n')
 env=os.environ.copy();env.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',HOME=str(run),XDG_CACHE_HOME=str(run/'cache'))
 cmd=[str(binary),'--renderer','software','--game',str(root/'private/project/game.toml'),'--bios',str(root/f'upstream/psxrecomp-{PIN}/bios/openbios.bin'),'--disc',str(root/'input/disc/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(a.port)]
 manifest={'binary':str(binary.relative_to(root)),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'command':cmd,'ps1_only':True,'sfc_integration':False,'renderer':'software','video_audio_driver':'dummy','physical_audio_controller_tested':False,'sdl_render_driver':env.get('SDL_RENDER_DRIVER'),'starvation_timeout_us':env.get('PSX_STARVATION_TIMEOUT_US','4000000')}
 (run/'launch.json').write_text(json.dumps(manifest,indent=2)+'\n')
 with (run/'runtime.log').open('w') as log:
  child=subprocess.Popen(cmd,cwd=run,env=env,stdout=log,stderr=subprocess.STDOUT)
  print(json.dumps({'pid':child.pid,'run':str(run),'port':a.port}),flush=True)
  try:
   while child.poll() is None:
    ready,_,_=select.select([sys.stdin],[],[],0.5)
    if not ready:continue
    line=sys.stdin.readline()
    if not line:break
    request=json.loads(line)
    if not isinstance(request,dict) or set(request)-{'command','arguments'}:raise ValueError('normal-control request required')
    result=query(a.port,request['command'],request.get('arguments',{}))
    print(json.dumps(result),flush=True)
    with (run/'controls.jsonl').open('a') as receipt:receipt.write(json.dumps({'request':request,'response':result})+'\n')
    if request['command']=='quit':break
   code=child.wait(timeout=10)
  finally:
   if child.poll() is None:
    child.terminate()
    try:child.wait(timeout=10)
    except subprocess.TimeoutExpired:child.kill();child.wait()
   code=child.returncode
   (run/'exit.json').write_text(json.dumps({'returncode':code})+'\n')
 assert hashlib.sha256(seed.read_bytes()).hexdigest()==seed_hash
 (run/'exit.json').write_text(json.dumps({'returncode':code})+'\n');print(json.dumps({'returncode':code}),flush=True)
if __name__=='__main__':main()
