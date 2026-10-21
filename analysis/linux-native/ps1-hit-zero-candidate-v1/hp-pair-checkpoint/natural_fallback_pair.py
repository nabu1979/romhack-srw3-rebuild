"""Compare normal/Square from the same naturally reached next-battle input. No input edits."""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,importlib.util,hashlib
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
s=importlib.util.spec_from_file_location('m',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
source=R/'private/run118-zero-natural-followthrough/second-defense-confirm.pst'
for n,kind,button in [(119,'normal',57343),(120,'square',32767)]:
 run=R/f'private/run{n}-natural-fallback-{kind}';assert not run.exists();port=4400+n
 env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
 child=subprocess.Popen([sys.executable,str(R/'public/recovery-build-20261019/launch_trial.py'),str(R/'build/runtime-v8-restored/SRW3_UI_hit_zero_pool_candidate'),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);print(child.stdout.readline().strip(),flush=True);receipts=[]
 def q(c,a=None):
  x=control.query(port,c,a or {});receipts.append({'command':c,'arguments':a or {},'response':x});return x
 try:
  d=run/'saves/openbios';d.mkdir(exist_ok=True);shutil.copy2(source,d/'state_8013C000_slot06.pst')
  for _ in range(30):
   try:q('savestate_status');break
   except (OSError,RuntimeError):time.sleep(1)
  assert q('savestate',{'op':'load','slot':6}).get('ok');time.sleep(1);q('press',{'buttons':65535,'frames':120});time.sleep(3);q('press',{'buttons':button,'frames':3})
  for i in range(90):
   time.sleep(2);assert q('savestate',{'op':'save','slot':10}).get('ok')
   for _ in range(80):
    time.sleep(.1);z=q('savestate_status')
    if not z.get('pending',True) and z.get('last_ok',False):break
   else:raise RuntimeError('save not completed')
   p=d/'state_8013C000_slot10.pst';v=m.metrics(m.ram(p),[58,8]);log=(run/'runtime.log').read_text()
   if 'fatal=' in log:raise RuntimeError('runtime failure')
   if v['current_participants']==[59,8] and v['vm']['operand']==0x80011d56 and v['vm']['depth']==6:
    shutil.copy2(p,run/'next-reaction.pst');q('present_shot',{'path':str(run/'next-reaction.png')});time.sleep(.3);q('present_shot_seq');(run/'result.json').write_text(json.dumps({'metrics':v,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'original_branch_fallback_events':log.count('original_branch_fallback'),'pool_restore_events':log.count('task_pool_snapshot_restored'),'metadata_restore_events':log.count('metadata_restored'),'binding_lines':[x for x in log.splitlines()if 'commit_complete=' in x][-3:]},indent=2)+'\n');print(run.name,v['result_records'],v['current_participants'],flush=True);break
  else:raise RuntimeError('next reaction not reached within bounded battle')
 finally:
  (run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n')
  try:child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
  except BrokenPipeError:pass
  try:print(child.communicate(timeout=20)[0],flush=True)
  except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
