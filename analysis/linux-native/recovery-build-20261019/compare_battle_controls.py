#!/usr/bin/env python3
"""Private normal-controller comparison. No new third-party license grant.
Uses a copied test checkpoint and display-only polling, never guest-memory edits.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time, threading
from pathlib import Path
from PIL import Image, ImageChops
from control import query

def main():
 p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('--button',type=int,choices=[57343,32767],required=True);p.add_argument('--port',type=int,default=4460);p.add_argument('--audit-phases',action='store_true');p.add_argument('--cpu-profile',action='store_true');a=p.parse_args()
 if a.cpu_profile and not a.audit_phases:raise ValueError('CPU profile requires explicit audit phases')
 root=Path(__file__).resolve().parents[2];run=a.run.absolute()
 if run.exists() or root/'private' not in run.parents:raise ValueError('fresh private run required')
 binary=root/'private/binaries'/('ps1-profile-skip-o2' if a.cpu_profile else 'ps1-wait-skip-o2');fixture=root/'private/run005-baseline/saves/openbios/state_8013C000_slot07.pst'
 expected=Image.open(root/'private/run007-wait-skip/returned.png').convert('RGB')
 # Status and action-menu regions distinguish actual return from the battle HUD.
 boxes=[(160,0,320,120),(136,128,190,220)]
 env=os.environ.copy();env['PSX_SRW_VISUAL_SCOPE_AUDIT']='1' if a.audit_phases else '0';env['PSX_SRW_VISUAL_CPU_PROFILE']='1' if a.cpu_profile else '0'
 child=subprocess.Popen([sys.executable,str(Path(__file__).with_name('launch_trial.py')),str(binary),str(run),'--port',str(a.port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
 first=child.stdout.readline();print(first.strip(),flush=True)
 receipts=[];result={'button':a.button,'poll_seconds':1,'diagnostic_audit':a.audit_phases,'cpu_profile':a.cpu_profile,'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'display_regions':boxes,'return_verified':False}
 try:
  dest=run/'saves/openbios';dest.mkdir(exist_ok=True);shutil.copy2(fixture,dest/fixture.name)
  for _ in range(30):
   try:receipt=query(a.port,'savestate',{'op':'load','slot':7});break
   except (OSError,RuntimeError):time.sleep(1)
  else:raise RuntimeError('debug server not ready')
  receipts.append(receipt);time.sleep(2)
  receipts.append(query(a.port,'savestate_status',{}))
  start=time.monotonic();phase_times={};stop=threading.Event()
  def watch():
   while not stop.wait(0.05):
    content=(run/'runtime.log').read_text()
    for label,needle in [('begin','[srw-visual-scope] begin=1 normal_end=0 cancel=0'),('end','[srw-visual-scope] begin=1 normal_end=1 cancel=0')]:
     if label not in phase_times and needle in content:phase_times[label]=time.monotonic()-start
  watcher=threading.Thread(target=watch,daemon=True)
  if a.audit_phases:watcher.start()
  receipts.append(query(a.port,'press',{'buttons':a.button,'frames':1 if a.button==32767 else 5}))
  for i in range(180):
   time.sleep(1);path=run/f'frame-{i:03}.png';r=query(a.port,'screenshot_file',{'path':str(path)});receipts.append(r)
   if not r.get('ok'):continue
   im=Image.open(path).convert('RGB')
   if im.size==expected.size and all(ImageChops.difference(im.crop(b),expected.crop(b)).getbbox() is None for b in boxes):
    result.update(return_verified=True,elapsed_to_observed_return_seconds=time.monotonic()-start,frame=path.name);break
  stop.set()
  if a.audit_phases:
   watcher.join();result['phase_observation_seconds_after_press']=phase_times;result['phase_poll_seconds']=0.05
  if result['return_verified']:
   receipts.append(query(a.port,'savestate',{'op':'save','slot':10}));time.sleep(1);receipts.append(query(a.port,'savestate_status',{}))
 finally:
  (run/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');(run/'comparison-controls.json').write_text(json.dumps(receipts,indent=2)+'\n')
  child.stdin.write('{"command":"quit","arguments":{}}\n');child.stdin.flush()
  try:out=child.communicate(timeout=20)[0]
  except subprocess.TimeoutExpired:child.terminate();out=child.communicate(timeout=10)[0]
  print(out,flush=True);print(json.dumps(result),flush=True)
if __name__=='__main__':main()
