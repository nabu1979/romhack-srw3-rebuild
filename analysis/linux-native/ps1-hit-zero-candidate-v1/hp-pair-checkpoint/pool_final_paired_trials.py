"""Authorized controlled-input trials; only existing normal control allowlist.
No diagnostic commands, direct memory edits, code patches or result fabrication.
"""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,importlib.util,hashlib
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
spec=importlib.util.spec_from_file_location('comparison',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
for hp,kind,button,number in [(10,'normal',57343,108),(10,'square',32767,109),(11,'normal',57343,110),(11,'square',32767,111)]:
 run=R/f'private/run{number:03}-hp{hp}-pair-{kind}';assert not run.exists();port=4400+number
 env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
 child=subprocess.Popen([sys.executable,str(R/'public/recovery-build-20261019/launch_trial.py'),str(R/'build/runtime-v8-restored/SRW3_UI_hit_zero_pool_candidate'),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
 print(child.stdout.readline().strip(),flush=True);receipts=[];observations=[]
 def q(cmd,args=None):
  response=control.query(port,cmd,args or {});receipts.append({'command':cmd,'arguments':args or {},'response':response});return response
 try:
  dest=run/'saves/openbios';dest.mkdir(exist_ok=True);source=C/f'stationary-input{hp}.pst';shutil.copy2(source,dest/'state_8013C000_slot06.pst')
  for attempt in range(30):
   try:q('savestate_status');break
   except (OSError,RuntimeError):time.sleep(1)
  assert q('savestate',{'op':'load','slot':6}).get('ok');time.sleep(1)
  assert q('press',{'buttons':65535,'frames':120}).get('ok');time.sleep(3)
  assert q('press',{'buttons':button,'frames':3}).get('ok');start=time.monotonic();nextsave=0;shot=0;final=None
  while time.monotonic()-start<300:
   elapsed=time.monotonic()-start
   if kind=='square' and elapsed<12:
    q('present_shot',{'path':str(run/f'present-{shot:03}.png')});time.sleep(.08);q('present_shot_seq');shot+=1
   if elapsed>=nextsave:
    q('savestate',{'op':'save','slot':10});time.sleep(.25);q('savestate_status');f=dest/'state_8013C000_slot10.pst'
    if f.exists():
     metrics=m.metrics(m.ram(f),[1,58]);observations.append({'elapsed':elapsed,'metrics':metrics});print(run.name,round(elapsed,2),metrics['vm'],metrics['result_records'],flush=True)
     if metrics['vm']['operand']==0x80010d03 and metrics['vm']['depth']==0 and metrics['result_records'][0][1]==hp-10 and metrics['result_records'][1][1]>0:
      final=f;break
    nextsave=elapsed+3
   time.sleep(.12 if kind=='square' else 1)
  if final is None:raise RuntimeError('did not return to expected normal MAP within bounded trial')
  q('screenshot_file',{'path':str(run/'final.png')})
  q('press',{'buttons':65503,'frames':1});time.sleep(.5)
  q('screenshot_file',{'path':str(run/'next-input-right.png')});q('savestate',{'op':'save','slot':11});time.sleep(.25)
  (run/'observations.json').write_text(json.dumps(observations,indent=2)+'\n')
 finally:
  (run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
  child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
  try:print(child.communicate(timeout=20)[0],flush=True)
  except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
