from pathlib import Path
import sys,subprocess,shutil,time,json,os,re
from PIL import Image,ImageChops
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'public/recovery-build-20261019'));import control
control.ALLOWED.update({'input_route_clear','input_route_append','input_route_start','input_route_stop'});q=control.query
run=r/'private/run072-zero-candidate-guard-normal';port=4472;assert not run.exists();binary=r/'build/runtime-v8-restored/SRW3_UI_hit_zero_candidate';env=os.environ.copy();env['PSX_SRW_NATIVE_SKIP_AUDIT']='1'
child=subprocess.Popen([sys.executable,str(r/'public/recovery-build-20261019/launch_trial.py'),str(binary),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
print(child.stdout.readline(),flush=True);receipts=[];summary={'normal_guard_route':True,'guest_state_writes_by_probe':False}
def call(c,a={}):
 x=q(port,c,a);receipts.append({'command':c,'args':a,'response':x});return x
try:
 d=run/'saves/openbios';d.mkdir(exist_ok=True);shutil.copy2(r/'private/run057-map-fallback-evade-rearm/saves/openbios/state_8013C000_slot07.pst',d/'state_8013C000_slot07.pst')
 for _ in range(40):
  try:call('input_route_clear');break
  except (OSError,RuntimeError):time.sleep(1)
 else:raise RuntimeError('server unavailable')
 seq=[(65535,120),(65471,1),(65535,8),(65471,1),(65535,8),(65471,1),(65535,8),(57343,1),(65535,12),(57343,1),(65535,3000)]
 for b,f in seq:assert call('input_route_append',{'buttons':b,'frames':f}).get('ok')
 assert call('input_route_start',{'on_load':1}).get('ok');assert call('savestate',{'op':'load','slot':7}).get('ok')
 expected=Image.open(r/'private/run067-v8-rebuilt-guard/before-pad.png').convert('RGB').crop((163,10,310,118))
 done=False
 for i in range(180):
  time.sleep(1)
  if i<10:continue
  image=run/f'progress-{i:03}.png';reply=call('screenshot_file',{'path':str(image)})
  if reply.get('ok') and ImageChops.difference(Image.open(image).convert('RGB').crop((163,10,310,118)),expected).getbbox() is None:
   done=True;summary['matching_post_guard_status_image']=image.name;break
 summary['normal_guard_status_matched']=done
 call('input_route_stop')
 if not done:raise RuntimeError('normal post-guard status not reached')
 time.sleep(2)
 call('savestate',{'op':'save','slot':11});time.sleep(2);call('savestate_status')
finally:
 (run/'probe.json').write_text(json.dumps(receipts,indent=2));(run/'summary.json').write_text(json.dumps(summary,indent=2))
 try:child.stdin.write('{"command":"quit","arguments":{}}\n');child.stdin.flush()
 except BrokenPipeError:pass
 try:print(child.communicate(timeout=20)[0],flush=True)
 except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
 print(summary,flush=True)
