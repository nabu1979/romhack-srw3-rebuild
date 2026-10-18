#!/usr/bin/env python3
"""ARM SFC-owned fixed exchange acceptance harness: normal controls and screenshots only."""
import argparse,hashlib,json,os,socket,subprocess,time
from pathlib import Path

def main():
 ap=argparse.ArgumentParser();ap.add_argument('binary',type=Path);ap.add_argument('fixture',type=Path);ap.add_argument('run',type=Path);ap.add_argument('--port',type=int,default=4454);a=ap.parse_args()
 b=Path(__file__).resolve().parents[2];run=a.run.resolve()
 if b/'private' not in run.parents or run.exists():raise ValueError('new private run only')
 state=b/'private/run014/saves/openbios/state_8013C000_slot07.pst'
 expected='e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421'
 before=hashlib.sha256(state.read_bytes()).hexdigest()
 if before!=expected:raise ValueError('state identity changed')
 saves=run/'saves/openbios';saves.mkdir(parents=True)
 (saves/state.name).write_bytes(state.read_bytes())
 env=os.environ.copy();env.update(SRW_SFC_OWNED_TRIAL='fixture-v1',SRW_SFC_OWNED_ROM=str(b/'private/sfc-source/srw3-original.sfc'),SRW_SFC_OWNED_BOOT=str(b/'private/project/disc/SLPS_025.30'),SRW_SFC_OWNED_RNG_FIXTURE=str(a.fixture.resolve()),LD_LIBRARY_PATH=str(b/'private/bullseye-target-root/usr/lib/aarch64-linux-gnu')+':'+str(b/'private/bullseye-target-root/lib/aarch64-linux-gnu'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',HOME=str(run),XDG_CACHE_HOME=str(run/'cache'))
 cmd=[str(b/'private/qemu-user-root/usr/bin/qemu-aarch64'),'-L',str(b/'private/bullseye-target-root'),str(a.binary.resolve()),'--renderer','software','--game',str(b/'private/project/game.toml'),'--bios',str(b/'psxrecomp/bios/openbios.bin'),'--disc',str(b/'private/decoded/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(a.port)]
 def query(command,**args):
  if command not in ('screenshot_file','savestate','press','quit'):raise ValueError('not a display/control request')
  with socket.create_connection(('127.0.0.1',a.port),timeout=3) as s:
   s.settimeout(10);s.sendall((json.dumps(dict(id=1,cmd=command,**args))+'\n').encode());data=b''
   while True:
    chunk=s.recv(65536)
    if not chunk:break
    data+=chunk
    try:return json.loads(data)
    except json.JSONDecodeError:pass
   raise RuntimeError('empty response')
 with (run/'runtime.log').open('w') as log:
  p=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
  try:
   for _ in range(240):
    if p.poll() is not None:raise RuntimeError('early exit '+str(p.returncode))
    try:
     with socket.create_connection(('127.0.0.1',a.port),timeout=1):pass
     break
    except OSError:time.sleep(.5)
   else:raise RuntimeError('no control endpoint')
   # The copied normal savestate is loaded before the feature's first admission.
   result=query('savestate',op='load',slot=7)
   print('load',result,flush=True)
   if result.get('ok') is not True:raise RuntimeError('load was not confirmed')
   time.sleep(1)
   result=query('press',buttons=57343,frames=5,pad_type=0,connected=1)
   print('confirm',result,flush=True)
   if result.get('ok') is not True:raise RuntimeError('input was not confirmed')
   for seconds in range(10,701,10):
    time.sleep(10)
    if p.poll() is not None:break
    print('frame',seconds,query('screenshot_file',path=str(run/f'frame_{seconds:03}.png')),flush=True)
   if p.poll() is None:
    try:print('quit_ack',query('quit'),flush=True)
    except (OSError,RuntimeError) as e:print('quit_ack_error',type(e).__name__,flush=True)
    try:p.wait(timeout=10)
    except subprocess.TimeoutExpired:raise RuntimeError('runtime did not exit after quit')
  finally:
   if p.poll() is None:
    p.terminate()
    try:p.wait(timeout=10)
    except subprocess.TimeoutExpired:p.kill();p.wait()
   if hashlib.sha256(state.read_bytes()).hexdigest()!=before:raise RuntimeError('original state changed')
   print('exit',p.returncode,flush=True)
if __name__=='__main__':main()
