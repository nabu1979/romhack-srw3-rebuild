#!/usr/bin/env python3
"""Private bounded normal-controller trial; no new third-party license grant.
No guest-memory edits, trace, or extra observation sites. Screenshots need review.
"""
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time
from PIL import Image, ImageChops
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'public/recovery-build-20261019'))
from control import query

def audit_status(text):
 """Only explicit fixed counters establish branch/commit, never an image alone."""
 failures=re.findall(r'token_failure=(\w+)',text)
 failure=next((x for x in failures if x!='none'),None)
 committed=bool(re.search(r'branch_accept=[1-9]\d* commit_complete=[1-9]\d*',text))
 return failure,committed

def main():
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('run',type=Path)
 p.add_argument('--route',choices=['player','enemy'],required=True);p.add_argument('--button',choices=['square','circle'],required=True);p.add_argument('--port',type=int,default=4462);a=p.parse_args()
 binary=a.binary.resolve();run=a.run.absolute()
 if ROOT/'private' not in binary.parents or ROOT/'private' not in run.parents or run.exists():raise ValueError('private existing binary and fresh run required')
 if a.route=='player':
  fixture=ROOT/'private/run013-player-continue/saves/openbios/state_8013C000_slot06.pst';slot=6
  expected=ROOT/'private/run013-player-continue/player-normal-later.png';boxes=[(0,0,100,120)]
 else:
  fixture=ROOT/'private/run005-baseline/saves/openbios/state_8013C000_slot07.pst';slot=7
  expected=ROOT/'private/run007-wait-skip/returned.png';boxes=[(160,0,320,120),(136,128,190,220)]
 image=Image.open(expected).convert('RGB');receipts=[]
 result={'route':a.route,'button':a.button,'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'poll_seconds':1,'timeout_seconds':180,'return_candidate':False,'image_review_required':True,'comparison_regions':boxes,'diagnostic_audit':os.environ.get('PSX_SRW_NATIVE_SKIP_AUDIT')=='1'}
 child=subprocess.Popen([sys.executable,str(ROOT/'public/recovery-build-20261019/launch_trial.py'),str(binary),str(run),'--port',str(a.port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 print(child.stdout.readline().strip(),flush=True)
 try:
  dest=run/'saves/openbios';dest.mkdir(exist_ok=True);shutil.copy2(fixture,dest/fixture.name)
  for _ in range(30):
   try:receipts.append(query(a.port,'savestate',{'op':'load','slot':slot}));break
   except (OSError,RuntimeError):time.sleep(1)
  else:raise RuntimeError('server unavailable')
  time.sleep(2);status=query(a.port,'savestate_status',{});receipts.append(status)
  if not(status.get('ok') and status.get('last_ok') and status.get('last_op')=='load' and not status.get('pending')):raise RuntimeError('load unverified')
  receipts.append(query(a.port,'screenshot_file',{'path':str(run/'before.png')}))
  start=time.monotonic();receipts.append(query(a.port,'press',{'buttons':32767 if a.button=='square' else 57343,'frames':1}))
  animation_seen=False
  for i in range(180):
   time.sleep(1);
   audit=(run/'runtime.log').read_text()
   failure,branch_committed=audit_status(audit)
   if a.button=='square' and failure:
    result['request_discarded']=failure;break
   path=run/f'frame-{i:03}.png';receipt=query(a.port,'screenshot_file',{'path':str(path)});receipts.append(receipt)
   if not receipt.get('ok'):continue
   im=Image.open(path).convert('RGB')
   animation_seen=animation_seen or im.size!=image.size
   eligible=branch_committed if a.button=='square' else animation_seen
   if eligible and im.size==image.size and all(ImageChops.difference(im.crop(b),image.crop(b)).getbbox() is None for b in boxes):
    result.update(return_candidate=True,elapsed_to_image_candidate_seconds=time.monotonic()-start,image=path.name);break
  if result['return_candidate']:
   receipts.append(query(a.port,'savestate',{'op':'save','slot':10}));time.sleep(1);receipts.append(query(a.port,'savestate_status',{}))
 finally:
  (run/'trial.json').write_text(json.dumps(result,indent=2)+'\n');(run/'trial-controls.json').write_text(json.dumps(receipts,indent=2)+'\n')
  child.stdin.write('{"command":"quit","arguments":{}}\n');child.stdin.flush()
  try:out=child.communicate(timeout=20)[0]
  except subprocess.TimeoutExpired:child.terminate();out=child.communicate(timeout=10)[0]
  print(out,flush=True);print(json.dumps(result),flush=True)
if __name__=='__main__':main()
