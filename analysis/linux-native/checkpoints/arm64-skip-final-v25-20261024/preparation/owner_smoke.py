"""Bounded no-listener owner cold-start smoke, isolated cards; no debug/game inputs."""
from pathlib import Path
import os,sys,time,json,subprocess,hashlib,socket,signal
R=Path(__file__).resolve().parents[2];O=R/'private/arm64-v25-owner-build';B=O/'SRW3_ARM64_v25_owner_trial';T=R/'private/arm64-v4-tooling';D=R/'private/arm-v25-owner-smoke';assert not D.exists();D.mkdir();(D/'saves').mkdir()
h=hashlib.sha256(B.read_bytes()).hexdigest();assert h==json.loads((O/'RESULT.json').read_text())['binary_sha256']
env={k:v for k,v in os.environ.items() if not k.startswith(('PSX_', 'QEMU_', 'SDL_'))};env.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',HOME=str(D),XDG_CACHE_HOME=str(D/'cache'),PSX_OVERLAY_AUTOCOMPILE_OFF='1',PSX_STARVATION_TIMEOUT_US='60000000')
cmd=[str(T/'qemu/usr/bin/qemu-aarch64'),'-U','LD_LIBRARY_PATH','-U','LD_PRELOAD','-U','LD_AUDIT','-L',str(T/'target'),str(B),'--renderer','software','--game',str(R/'private/project/game.toml'),'--bios',str(R/'build/arm64-v17/bios/openbios.bin'),'--disc',str(R/'input/disc/SRW3_UI_20261013.cue'),'--memcard-dir',str(D/'saves'),'--debug-port','4609']
(D/'launch.json').write_text(json.dumps({'command':cmd,'binary_sha256':h,'state_load':False,'physical_device':False},indent=2)+'\n');observed=[];started=False;completed=False;error=None
with (D/'runtime.log').open('w')as log:
 child=subprocess.Popen(cmd,cwd=D,env=env,stdout=log,stderr=subprocess.STDOUT)
 start=time.monotonic()
 try:
  while time.monotonic()-start<900:
   time.sleep(2)
   if child.poll()is not None:raise RuntimeError('owner exited before smoke complete')
   text=(D/'runtime.log').read_text(errors='replace');listening_log='LISTENING on'in text
   with socket.socket()as sock:
    sock.settimeout(.2);reachable=sock.connect_ex(('127.0.0.1',4609))==0
   inodes=set()
   for f in Path(f'/proc/{child.pid}/fd').iterdir():
    try:v=os.readlink(f)
    except FileNotFoundError:continue
    if v.startswith('socket:['):inodes.add(v[8:-1])
   listeners=[]
   for proto in ['tcp','tcp6']:
    for line in Path(f'/proc/{child.pid}/net/{proto}').read_text().splitlines()[1:]:
     fields=line.split()
     if fields[3]=='0A'and fields[9]in inodes:listeners.append({'protocol':proto,'local':fields[1],'inode':fields[9]})
   observed.append({'seconds':round(time.monotonic()-start,3),'debug_port_reachable':reachable,'owned_tcp_listeners':listeners,'listening_log':listening_log})
   assert not reachable and not listeners and not listening_log,'unexpected owner listener'
   if 'thread scheduler = HLE'in text:
    if not started:started=time.monotonic()
    if time.monotonic()-started>=45:completed=True;break
  else:raise RuntimeError('owner cold-start scheduler not reached')
 except Exception as exc:
  error=repr(exc)
 finally:
  child.send_signal(signal.SIGTERM)if child.poll()is None else None
  try:rc=child.wait(timeout=30)
  except subprocess.TimeoutExpired:child.kill();rc=child.wait()
  same=hashlib.sha256(B.read_bytes()).hexdigest()==h
  report={'binary_sha256':h,'binary_unchanged':same,'scheduler_reached':bool(started),'observations':observed,'stop_method':'SIGTERM after bounded cold-start; not normal controller quit','returncode':rc,'smoke_completed':completed,'error':error,'observed_no_tcp_listener':bool(observed)and all(not x['debug_port_reachable']and not x['owned_tcp_listeners']and not x['listening_log']for x in observed),'no_state_load':True,'controller_or_audio_tested':False,'cold_title_visual_verified':False}
  (D/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='observations'}),flush=True)
assert same and completed and error is None
