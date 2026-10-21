"""Existing candidate, immutable inputs, normal controls only. Reload != natural next battle."""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,importlib.util,hashlib,re
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
s=importlib.util.spec_from_file_location('comparison',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
for hp,num in [(10,116),(11,117)]:
 run=R/f'private/run{num}-hp{hp}-epoch-reuse';port=4400+num;assert not run.exists()
 env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
 child=subprocess.Popen([sys.executable,str(R/'public/recovery-build-20261019/launch_trial.py'),str(R/'build/runtime-v8-restored/SRW3_UI_hit_zero_pool_candidate'),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
 print(child.stdout.readline().strip(),flush=True);receipts=[];results=[]
 def q(c,a=None):
  x=control.query(port,c,a or {});receipts.append({'command':c,'arguments':a or {},'response':x});return x
 def save(name):
  prev=q('savestate_status');assert q('savestate',{'op':'save','slot':10}).get('ok')
  for _ in range(80):
   time.sleep(.1);st=q('savestate_status')
   if not st.get('pending',True) and st.get('last_ok',False):break
  else:raise RuntimeError('save incomplete '+str(st))
  p=run/'saves/openbios/state_8013C000_slot10.pst';out=run/(name+'.pst');shutil.copy2(p,out);return m.metrics(m.ram(out),[1,58])
 def shot(name):
  before=q('present_shot_seq');assert q('present_shot',{'path':str(run/(name+'.png'))}).get('ok')
  for _ in range(30):
   time.sleep(.1);x=q('present_shot_seq')
   if (run/(name+'.png')).exists():return
  raise RuntimeError('composed capture incomplete')
 try:
  dest=run/'saves/openbios';dest.mkdir(exist_ok=True);source=C/f'stationary-input{hp}.pst';shutil.copy2(source,dest/'state_8013C000_slot06.pst')
  for _ in range(30):
   try:q('savestate_status');break
   except (OSError,RuntimeError):time.sleep(1)
  for cycle,(kind,b) in enumerate([('square',32767),('normal',57343),('square',32767)],1):
   assert q('savestate',{'op':'load','slot':6}).get('ok');time.sleep(1)
   assert q('press',{'buttons':65535,'frames':120}).get('ok');time.sleep(3)
   logstart=len((run/'runtime.log').read_text());assert q('press',{'buttons':b,'frames':3}).get('ok');start=time.monotonic()
   for attempt in range(90):
    time.sleep(2);v=save(f'cycle{cycle}-latest');log=(run/'runtime.log').read_text()[logstart:]
    if 'fatal=' in log or re.search(r'token_failure=(?!none)\w+',log):raise RuntimeError('candidate failure '+log[-1500:])
    if v['vm']['operand']==0x80010d03 and v['vm']['depth']==0 and v['result_records'][0][1]==hp-10 and v['result_records'][1][1]==446:
     if kind=='square' and not ('metadata_restored' in log and 'task_pool_snapshot_restored' in log):raise RuntimeError('missing restoration evidence')
     shutil.copy2(run/f'cycle{cycle}-latest.pst',run/f'cycle{cycle}-final.pst');shot(f'cycle{cycle}-map');break
   else:raise RuntimeError('battle did not finish in bounded trial')
   for direction in [65503,65407]:
    assert q('press',{'buttons':65535,'frames':8}).get('ok');time.sleep(.2)
    assert q('press',{'buttons':direction,'frames':1}).get('ok');time.sleep(.5)
   continued=save(f'cycle{cycle}-continued');shot(f'cycle{cycle}-continued')
   row={'cycle':cycle,'mode':kind,'elapsed_host_seconds':time.monotonic()-start,'final_metrics':v,'continued_metrics':continued,'pool_restore_events':log.count('task_pool_snapshot_restored'),'metadata_restore_events':log.count('metadata_restored'),'zero_events':log.count('zero_hit_root_seen'),'binding_lines':[l for l in log.splitlines() if 'bounded_pair_source_identity' in l or 'commit_complete=' in l][-6:]};results.append(row)
   (run/'cycle-results.json').write_text(json.dumps(results,indent=2)+'\n');print(run.name,'cycle',cycle,kind,'MAP',v['result_records'],'restore',row['pool_restore_events'],flush=True)
 finally:
  (run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
  try:child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
  except BrokenPipeError:pass
  try:print(child.communicate(timeout=20)[0],flush=True)
  except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
