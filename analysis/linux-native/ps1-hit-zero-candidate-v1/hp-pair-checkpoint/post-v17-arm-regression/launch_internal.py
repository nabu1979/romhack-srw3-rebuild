#!/usr/bin/env python3
"""Internal ARM17 trials: one controlled input, or a cold copy of the exited trial card."""
from pathlib import Path
import argparse,functools,hashlib,json,os,re,select,subprocess,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'public/recovery-build-20261019'))
from control import query
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
def main():
 ap=argparse.ArgumentParser();ap.add_argument('run',type=Path);ap.add_argument('--mode',choices=['combat','cold'],required=True);ap.add_argument('--port',type=int,required=True);a=ap.parse_args()
 run=a.run.absolute();binary=R/'build/arm64-v17/SRW3_ARM64_v17_internal_candidate';audit=read(binary.parent/'ELF_AUDIT.json')
 binary_hash=sha(binary);assert binary_hash==audit['binary_sha256']
 assert run==run.resolve() and R/'private' in run.parents and not run.exists() and 1024<=a.port<=65535
 env={k:v for k,v in os.environ.items()if not k.startswith(('PSX_','QEMU_'))};env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000',SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',HOME=str(run),XDG_CACHE_HOME=str(run/'cache'))
 run.mkdir(parents=True);saves=run/'saves';saves.mkdir();originals={binary:binary_hash};seedinfo={};loads=0
 if a.mode=='combat':
  source=R/'private/restored-inputs/controlled-defense62-7-hp12.pst';sourcehash=sha(source)
  # This exact independently verified controlled source is also the x86 run241 input.
  assert sourcehash==sha(R/'private/run241-v17-continuation/saves/openbios/state_8013C000_slot06.pst')
  d=saves/'openbios';d.mkdir();target=d/'state_8013C000_slot06.pst'
  with target.open('xb')as f:f.write(source.read_bytes())
  assert sha(target)==sourcehash;originals[source]=sourcehash;seedinfo={'mode':a.mode,'source':str(source.relative_to(R)),'sha256':sourcehash,'copied_before_start':True}
 else:
  source_run=R/'private/run245-arm17-continuation';source=source_run/'saves/card1.mcd';receipt=read(source_run/'card-after-exit.json')
  assert read(source_run/'exit.json')['returncode']==0 and receipt['ui_save_complete'] and receipt['binary_sha256']==binary_hash
  assert read(source_run/'launch.json')['binary_sha256']==binary_hash
  for proc in Path('/proc').glob('[0-9]*'):
   if int(proc.name)==os.getpid():continue
   try:
    if str(source_run).encode()in(proc/'cmdline').read_bytes()or(proc/'cwd').resolve()==source_run:raise RuntimeError('live source writer')
   except(FileNotFoundError,ProcessLookupError,PermissionError):pass
  raw=source.read_bytes();sourcehash=sha(source);assert sourcehash==receipt['sha256'] and len(raw)==131072 and raw[:2]==b'MC'
  assert all(functools.reduce(lambda x,y:x^y,raw[i*128:(i+1)*128],0)==0 for i in range(16))
  assert any(raw[i*128]==0x51 for i in range(1,16))
  with(saves/'card1.mcd').open('xb')as f:f.write(raw)
  originals[source]=sourcehash;seedinfo={'mode':a.mode,'source':str(source.relative_to(R)),'sha256':sourcehash,'copied_before_start':True,'no_PST_load':True}
 qemu=R/'private/arm64-v4-tooling/qemu/usr/bin/qemu-aarch64';targetroot=R/'private/arm64-v4-tooling/target'
 cmd=[str(qemu),'-U','LD_LIBRARY_PATH','-U','LD_PRELOAD','-U','LD_AUDIT','-L',str(targetroot),str(binary),'--renderer','software','--game',str(R/'private/project/game.toml'),'--bios',str(R/'upstream/psxrecomp-53a057f548cd1f93f1b4d8300caaeded72f4160d/bios/openbios.bin'),'--disc',str(R/'input/disc/SRW3_UI_20261013.cue'),'--memcard-dir',str(saves),'--debug-port',str(a.port)]
 (run/'seed.json').write_text(json.dumps(seedinfo,indent=2)+'\n');(run/'launch.json').write_text(json.dumps({'binary':str(binary.relative_to(R)),'binary_sha256':binary_hash,'command':cmd,'mode':a.mode,'explicit_QEMU_not_hardware':True,'inherited_PSX_QEMU_removed':True,'guest_loader_env_unset':True},indent=2)+'\n')
 error=None
 with(run/'runtime.log').open('w')as log:
  child=subprocess.Popen(cmd,cwd=run,env=env,stdout=log,stderr=subprocess.STDOUT);print(json.dumps({'pid':child.pid,'run':str(run),'port':a.port}),flush=True)
  try:
   while child.poll()is None:
    if not select.select([sys.stdin],[],[],0.5)[0]:continue
    line=sys.stdin.readline()
    if not line:break
    req=json.loads(line);assert isinstance(req,dict)and not(set(req)-{'command','arguments'})
    args=req.get('arguments',{});assert isinstance(args,dict)and not({'cmd','id'}&set(args))
    assert req['command']in {'press','present_shot','savestate','savestate_status','quit'}
    if req['command']=='savestate':
     if args.get('op')=='load':assert a.mode=='combat'and loads==0 and args.get('slot')==6;loads+=1
     else:assert args.get('op')=='save'
    runtime=(run/'runtime.log').read_text(errors='replace')
    if re.search(r'token_failure=(?!none)\S+',runtime) or '[srw-map-fatal]' in runtime:
     assert req['command'] in {'savestate','savestate_status','present_shot','quit'} and not(req['command']=='savestate' and args.get('op')=='load'),'failure: preserve checkpoint only'
    try:result=query(a.port,req['command'],args)
    except(OSError,RuntimeError)as e:result={'ok':False,'transport_error':repr(e),'outcome_uncertain':True}
    print(json.dumps(result),flush=True)
    with(run/'controls.jsonl').open('a')as f:f.write(json.dumps({'request':req,'response':result})+'\n')
    if req['command']=='quit':break
   child.wait(timeout=15)
  except BaseException as e:error=repr(e);raise
  finally:
   if child.poll()is None:
    child.terminate()
    try:child.wait(timeout=15)
    except subprocess.TimeoutExpired:child.kill();child.wait()
   keep={str(p.relative_to(R)):sha(p)==h for p,h in originals.items()};(run/'preservation.json').write_text(json.dumps({'all_unchanged':all(keep.values()),'files':keep,'loads_requested':loads,'error':error})+'\n');(run/'exit.json').write_text(json.dumps({'returncode':child.returncode})+'\n');assert all(keep.values())
 print(json.dumps({'returncode':child.returncode}),flush=True)
if __name__=='__main__':main()
