"""Bounded death-callback recovery pair, normal UI only; original inputs unchanged."""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,importlib.util,hashlib,re
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
s=importlib.util.spec_from_file_location('m',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
source=R/'private/run123-zero-full-phase/phase-a-defense-060.pst';source_hash=hashlib.sha256(source.read_bytes()).hexdigest();binary=R/'build/runtime-v8-restored/SRW3_UI_b9_continuation_v3_candidate'
for n,kind,button in [(137,'square',32767),(138,'normal',57343)]:
 run=R/f'private/run{n}-b9-recovery-{kind}';assert not run.exists();port=4400+n;receipts=[];result={'kind':kind,'source_sha256':source_hash,'candidate_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'status':'running'}
 env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
 child=subprocess.Popen([sys.executable,str(R/'public/recovery-build-20261019/launch_trial.py'),str(binary),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);print(child.stdout.readline().strip(),flush=True)
 def q(cmd,args=None):
  z=control.query(port,cmd,args or {});receipts.append({'command':cmd,'arguments':args or {},'response':z});(run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n');return z
 def press(b,wait=.5):
  assert q('press',{'buttons':65535,'frames':8}).get('ok');time.sleep(.4);assert q('press',{'buttons':b,'frames':1}).get('ok');time.sleep(wait);assert q('press',{'buttons':65535,'frames':8}).get('ok')
 def save(name):
  assert q('savestate',{'op':'save','slot':10}).get('ok')
  for _ in range(100):
   time.sleep(.1);z=q('savestate_status')
   if not z.get('pending',True) and z.get('last_ok',False):break
  else:raise RuntimeError('save pending; not success')
  path=run/(name+'.pst');assert not path.exists();shutil.copy2(run/'saves/openbios/state_8013C000_slot10.pst',path);r=m.ram(path);v=m.metrics(r,[1,8,9,58,59,64,65,66]);v['reaction_menu']=[m.u(r,a,1)for a in [0x8013c12c,0x80156173,0x80152660]]
  log=(run/'runtime.log').read_text();failures=[x for x in re.findall(r'token_failure=(\w+)',log)if x!='none']
  if failures or 'fatal=' in log:raise RuntimeError('candidate rejection: '+','.join(failures))
  return path,v
 def await_next(prefix,allow_dialogue):
  start=time.monotonic();acks=0;i=0
  while time.monotonic()-start<600:
   time.sleep(2);path,v=save(f'{prefix}-{i:03}');i+=1
   if v['vm']['operand']==0x80016507:
    if not allow_dialogue or acks>=2:raise RuntimeError('known dialogue remains; checkpoint preserved')
    q('present_shot',{'path':str(run/f'{prefix}-dialogue-{acks}.png')});time.sleep(1.5);press(57343);acks+=1;continue
   if v['vm']['operand']==0x80011d56 and v['reaction_menu']==[11,0,0]:return path,v
   if v['vm']['operand']==0x80010d03 and v['vm']['depth']==0:return path,v
  raise RuntimeError('encounter deadline; checkpoint preserved')
 try:
  d=run/'saves/openbios';d.mkdir(exist_ok=True);shutil.copy2(source,d/'state_8013C000_slot06.pst')
  for _ in range(30):
   try:q('savestate_status');break
   except (OSError,RuntimeError):time.sleep(1)
  assert q('savestate',{'op':'load','slot':6}).get('ok');time.sleep(1);q('press',{'buttons':65535,'frames':120});time.sleep(3);press(button)
  path,v=await_next('death',True);shutil.copy2(path,run/'after-death.pst');result['after_death']=v;print(kind,'after death',v['vm'],v['current_participants'],flush=True)
  if kind=='square':
   log=(run/'runtime.log').read_text();last=[x for x in log.splitlines()if 'commit_complete='in x][-1];result['death_binding']=last
   if not re.search(r'commit_complete=1\b',last):raise RuntimeError('death original commit/outer exit not proved')
   if v['current_participants']!=[65,1] or v['vm']['operand']!=0x80011d56:raise RuntimeError('unexpected next reaction; no guessed input')
   for _ in range(3):press(65471)
   press(57343);_,defense=save('next-defense-confirm')
   if defense['selected_actions'][1]!=252:raise RuntimeError('next Defense not selected')
   press(32767);path,v=await_next('next',False);shutil.copy2(path,run/'after-next.pst');result['after_next']=v
   log=(run/'runtime.log').read_text();last=[x for x in log.splitlines()if 'commit_complete='in x][-1];result['next_binding']=last
   if not re.search(r'commit_complete=2\b',last) or not re.search(r'completed=1\b',last):raise RuntimeError('next Square commit not proved')
   print('square second commit',v['vm'],v['current_participants'],flush=True)
  result['status']='bounded_success'
 except Exception as e:
  result['status']='failed';result['error']=repr(e);raise
 finally:
  (run/'result.json').write_text(json.dumps(result,indent=2)+'\n')
  try:child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
  except BrokenPipeError:pass
  try:print(child.communicate(timeout=20)[0],flush=True)
  except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
  assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
