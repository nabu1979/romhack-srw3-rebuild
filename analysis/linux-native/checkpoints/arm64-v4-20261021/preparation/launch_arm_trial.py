#!/usr/bin/env python3
"""Run an existing private PS1 build with isolated saves and normal local controls.
New authored private utility; no additional third-party license grant.
"""
import argparse,hashlib,json,os,subprocess,sys,time,select
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2]/'public/recovery-build-20261019'))
from control import query
from pathlib import Path
PIN='53a057f548cd1f93f1b4d8300caaeded72f4160d'
def main():
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('run',type=Path);p.add_argument('--port',type=int,default=4459);a=p.parse_args()
 root=Path(__file__).resolve().parents[2];binary=a.binary.resolve();run=a.run.absolute()
 if root not in binary.parents or not binary.is_file():raise ValueError('existing local build required')
 if run!=run.resolve() or root/'private' not in run.parents or run.exists():raise ValueError('fresh private run required')
 if not 1024<=a.port<=65535:raise ValueError('unprivileged local port required')
 run.mkdir(parents=True);(run/'saves').mkdir()
 env=os.environ.copy();env.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',HOME=str(run),XDG_CACHE_HOME=str(run/'cache'))
 cmd=[str(binary),'--renderer','software','--game',str(root/'private/project/game.toml'),'--bios',str(root/f'upstream/psxrecomp-{PIN}/bios/openbios.bin'),'--disc',str(root/'input/disc/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(a.port)]
 manifest={'binary':str(binary.relative_to(root)),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'command':cmd,'ps1_only':True,'sfc_integration':False,'renderer':'software','video_audio_driver':'dummy','physical_audio_controller_tested':False,'sdl_render_driver':env.get('SDL_RENDER_DRIVER'),'starvation_timeout_us':env.get('PSX_STARVATION_TIMEOUT_US','4000000')}
 cmd=[str(root/'private/arm64-v4-tooling/qemu/usr/bin/qemu-aarch64'),'-U','LD_LIBRARY_PATH','-U','LD_PRELOAD','-U','LD_AUDIT','-L',str(root/'private/arm64-v4-tooling/target')]+cmd
 manifest['command']=cmd;manifest['execution']='explicit QEMU user mode; not handheld';manifest['guest_LD_LIBRARY_PATH']='unset';manifest['guest_LD_PRELOAD']='unset';manifest['guest_LD_AUDIT']='unset'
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
 (run/'exit.json').write_text(json.dumps({'returncode':code})+'\n');print(json.dumps({'returncode':code}),flush=True)
if __name__=='__main__':main()
