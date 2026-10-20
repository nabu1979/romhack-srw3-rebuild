#!/usr/bin/env python3
"""Private normal-pad replay test. No new third-party license grant."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,time,re
from PIL import Image,ImageChops
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'public/recovery-build-20261019'))
import control
control.ALLOWED.update({'input_route_clear','input_route_append','input_route_start','input_route_stop','input_route_status'})
from control import query
sys.path.insert(0,str(ROOT/'public/ps1-native-route-recipe-v1'))
from trial import audit_status

def visible_map(im):
 # Exclude black transition frames; dimensions alone are insufficient.
 return im.size in ((320,230),(320,240)) and sum(1 for r,g,b in im.convert('RGB').getdata() if max(r,g,b)>32)>1000

def main():
 p=argparse.ArgumentParser();p.add_argument('--enemy-choice',choices=['counter','defend','evade'],default='counter');p.add_argument('--fixture',type=Path);p.add_argument('--diagnostic-after-presentation',type=float);p.add_argument('binary',type=Path);p.add_argument('run',type=Path);p.add_argument('--follow-circle',action='store_true');p.add_argument('--follow-square',action='store_true');p.add_argument('--route',choices=['player','enemy'],default='player');p.add_argument('--button',choices=['square','circle'],required=True);p.add_argument('--port',type=int,default=4462);a=p.parse_args()
 binary=a.binary.resolve();run=a.run.absolute();port=a.port
 if ROOT/'private' not in binary.parents or ROOT/'private' not in run.parents or run.exists():raise ValueError('private existing binary and fresh run required')
 fixture=ROOT/('private/run013-player-continue/saves/openbios/state_8013C000_slot06.pst' if a.route=='player' else 'private/run005-baseline/saves/openbios/state_8013C000_slot07.pst');slot=6 if a.route=='player' else 7
 if a.fixture:
  fixture=a.fixture.resolve()
  if ROOT/'private' not in fixture.parents or not fixture.is_file():raise ValueError('existing private fixture required')
 expected=Image.open(ROOT/('private/run013-player-continue/player-normal-later.png' if a.route=='player' else 'private/run007-wait-skip/returned.png')).convert('RGB');boxes=[(0,0,100,120)] if a.route=='player' else [(160,0,320,120),(136,128,190,220)]
 result={'route':a.route,'button':a.button,'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'fixture_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),'input_sequence':[{'buttons':65535,'frames':120},{'buttons':32767 if a.button=='square' else 57343,'frames':1},{'buttons':65535,'frames':3000}],'arm':'successful savestate load before ordinary frame sampling','return_candidate':False,'settle_seconds':5,'guest_memory_modified_by_test':False}
 if a.enemy_choice!='counter':
  if a.route!='enemy':raise ValueError('enemy choice requires enemy route')
  result['enemy_choice']=a.enemy_choice
  result['input_sequence']=[{'buttons':65535,'frames':120}]+[step for _ in range(3 if a.enemy_choice=='defend' else 2) for step in ({'buttons':65471,'frames':1},{'buttons':65535,'frames':8})]+[{'buttons':57343,'frames':1},{'buttons':65535,'frames':12}]+result['input_sequence'][1:]
 receipts=[]
 env=os.environ.copy();env['PSX_SRW_NATIVE_SKIP_AUDIT']='1'
 child=subprocess.Popen([sys.executable,str(ROOT/'public/recovery-build-20261019/launch_trial.py'),str(binary),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
 print(child.stdout.readline().strip(),flush=True)
 try:
  dest=run/'saves/openbios';dest.mkdir(exist_ok=True);shutil.copy2(fixture,dest/f'state_8013C000_slot{slot:02}.pst')
  for _ in range(30):
   try:r=query(port,'input_route_clear',{});break
   except (OSError,RuntimeError):time.sleep(1)
  else:raise RuntimeError('server unavailable')
  receipts.append(r)
  for step in result['input_sequence']:
   r=query(port,'input_route_append',step);receipts.append(r);assert r.get('ok')
  r=query(port,'input_route_start',{'on_load':1});receipts.append(r);assert r.get('ok')
  start=time.monotonic();r=query(port,'savestate',{'op':'load','slot':slot});receipts.append(r);assert r.get('ok')
  animation_seen=False;presentation_observed=None
  for i in range(360):
   time.sleep(0.25)
   log=(run/"runtime.log").read_text()
   if "[srw-map-presentation] fatal=" in log:
    result["presentation_fatal"]=log.split("[srw-map-presentation] fatal=")[-1].splitlines()[0];break
   if a.diagnostic_after_presentation is not None and '[srw-map-presentation] begin ' in log:
    if presentation_observed is None:presentation_observed=time.monotonic()
    if time.monotonic()-presentation_observed>=a.diagnostic_after_presentation:
     receipts.append(query(port,'savestate',{'op':'save','slot':11}));time.sleep(1)
     receipts.append(query(port,'savestate_status',{}));receipts.append(query(port,'screenshot_file',{'path':str(run/'diagnostic.png')}))
     result['diagnostic_checkpoint_only']=True;break
   status=query(port,'savestate_status',{});receipts.append(status)
   if not(status.get('last_ok') and status.get('last_op')=='load' and not status.get('pending')):continue
   failure,committed=audit_status((run/'runtime.log').read_text())
   if a.button=='square' and failure:
    result.setdefault('request_discarded',failure)
    if not committed:break
    result['post_commit_guard_failure']=True
   path=run/f'frame-{i:03}.png';r=query(port,'screenshot_file',{'path':str(path)});receipts.append(r)
   if not r.get('ok'):continue
   im=Image.open(path).convert('RGB');animation_seen=animation_seen or im.size!=expected.size
   if (committed if a.button=='square' else animation_seen) and im.size==expected.size and visible_map(im) and (a.fixture or a.enemy_choice!='counter' or all(ImageChops.difference(im.crop(b),expected.crop(b)).getbbox() is None for b in boxes)):
    result.update(return_candidate=True,image=path.name,seconds_since_load_request=time.monotonic()-start,return_observed_monotonic=time.monotonic());break
  if not result.get('presentation_fatal'):receipts.append(query(port,'input_route_status',{}))
  log=(run/'runtime.log').read_text()
  result['presentation_events']=[line for line in log.splitlines() if '[srw-map-presentation]' in line]
  for line in log.splitlines():
   if '[srw-native-skip]' in line and ' input_accept=1 ' in line:
    match=re.search(r'monotonic_seconds=([0-9.]+)',line)
    if match:
     result['square_sample_monotonic']=float(match[1])
     if 'return_observed_monotonic' in result:result['square_sample_to_observed_candidate_seconds']=result['return_observed_monotonic']-float(match[1])
     break
  if result['return_candidate']:
   time.sleep(result['settle_seconds']);receipts.append(query(port,'screenshot_file',{'path':str(run/'settled.png')}));receipts.append(query(port,'savestate',{'op':'save','slot':10}));time.sleep(1);receipts.append(query(port,'savestate_status',{}))
   if a.follow_circle or a.follow_square:
    if a.follow_circle and a.follow_square:raise ValueError('choose one follow-up button')
    if a.route!='enemy':raise ValueError('follow-circle requires existing enemy prompt')
    receipts.append(query(port,'input_route_stop',{}));time.sleep(0.1)
    # A map image may be enemy movement, not the next confirmation prompt.
    prompt_ready=False
    for wait_index in range(60):
     path=run/f'follow-wait-{wait_index:03}.png';receipts.append(query(port,'screenshot_file',{'path':str(path)}))
     if path.exists():
      im=Image.open(path).convert('RGB')
      if im.size==expected.size and ImageChops.difference(im.crop((136,128,190,220)),expected.crop((136,128,190,220))).getbbox() is None:
       prompt_ready=True;break
     time.sleep(0.5)
    if not prompt_ready:raise RuntimeError('next enemy prompt not visually established')
    receipts.append(query(port,'press',{'buttons':32767 if a.follow_square else 57343,'frames':1}))
    second={'button':'square' if a.follow_square else 'circle','animation_seen':False,'map_candidate':False}
    for j in range(120):
     time.sleep(1);path=run/f'follow-{j:03}.png';r=query(port,'screenshot_file',{'path':str(path)});receipts.append(r)
     if not r.get('ok'):continue
     im=Image.open(path)
     if im.size!=expected.size:
      second['animation_seen']=True;second.setdefault('animation_image',path.name)
     elif visible_map(im) and (second['animation_seen'] or (a.follow_square and 'branch_accept=2 commit_complete=2' in (run/'runtime.log').read_text())):
      second.update(map_candidate=True,image=path.name);break
    time.sleep(3);receipts.append(query(port,'screenshot_file',{'path':str(run/'follow-settled.png')}));receipts.append(query(port,'savestate',{'op':'save','slot':11}));time.sleep(1);receipts.append(query(port,'savestate_status',{}))
    result['next_battle']=second
 finally:
  (run/'trial.json').write_text(json.dumps(result,indent=2)+'\n');(run/'trial-controls.json').write_text(json.dumps(receipts,indent=2)+'\n')
  try:
   child.stdin.write('{"command":"quit","arguments":{}}\n');child.stdin.flush()
  except BrokenPipeError:pass
  try:out=child.communicate(timeout=20)[0]
  except subprocess.TimeoutExpired:child.terminate();out=child.communicate(timeout=10)[0]
  print(out,flush=True);print(json.dumps(result),flush=True)
if __name__=='__main__':main()
