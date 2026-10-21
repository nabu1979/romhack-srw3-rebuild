"""One exact-pair battle then interactive normal controls. No reload after first battle."""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,importlib.util,re
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
s=importlib.util.spec_from_file_location('comparison',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
run=R/'private/run144-zero-full-phase-v4';port=4544;assert not run.exists()
env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
child=subprocess.Popen([sys.executable,str(R/'public/recovery-build-20261019/launch_trial.py'),str(R/'build/runtime-v8-restored/SRW3_UI_b9_continuation_v4_candidate'),str(run),'--port',str(port)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
print(child.stdout.readline().strip(),flush=True);receipts=[]
def q(c,a=None):
 x=control.query(port,c,a or {});receipts.append({'command':c,'arguments':a or {},'response':x});(run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n');return x
def save(name):
 assert q('savestate',{'op':'save','slot':10}).get('ok')
 for _ in range(80):
  time.sleep(.1);st=q('savestate_status')
  if not st.get('pending',True) and st.get('last_ok',False):break
 else:raise RuntimeError('save incomplete')
 p=run/'saves/openbios/state_8013C000_slot10.pst';out=run/(name+'.pst');assert not out.exists();shutil.copy2(p,out);r=m.ram(out);v=m.metrics(r,[1,6,8,9,10,58,59]);v['reaction_menu']=[m.u(r,a,1)for a in [0x8013c12c,0x80156173,0x80152660]];print(json.dumps({'snapshot':name,'vm':v['vm'],'participants':v['current_participants'],'actions':v['selected_actions'],'results':v['result_records'],'HP':{a:x['HP']for a,x in v['actors'].items()},'menu':v['reaction_menu']}),flush=True);return v
try:
 dest=run/'saves/openbios';dest.mkdir(exist_ok=True);shutil.copy2(C/'stationary-input10.pst',dest/'state_8013C000_slot06.pst')
 for _ in range(30):
  try:q('savestate_status');break
  except (OSError,RuntimeError):time.sleep(1)
 assert q('savestate',{'op':'load','slot':6}).get('ok');time.sleep(1);q('press',{'buttons':65535,'frames':120});time.sleep(3);q('press',{'buttons':32767,'frames':3})
 for i in range(90):
  time.sleep(2);v=save(f'first-{i:02}')
  if v['vm']['operand']==0x80010d03 and v['vm']['depth']==0 and v['result_records'][0][1]==0 and v['result_records'][1][1]==446:break
 else:raise RuntimeError('first battle bound')
 print('READY: normal control JSON; {"snapshot":"name"} for read-only saved metrics; no reload permitted.',flush=True)
 for line in sys.stdin:
  a=json.loads(line)
  if a.get('finish'):break
  if 'snapshot' in a:save(a['snapshot']);continue
  if 'run_phase' in a:
   mode=a['run_phase'];assert mode in ['normal','square'];button=57343 if mode=='normal' else 32767
   prefix=a['prefix'];start=time.monotonic();count=0
   while True:
    time.sleep(2);v=save(f'{prefix}-{count:03}');count+=1
    log=(run/'runtime.log').read_text()
    if 'fatal=' in log or any(x!='none' for x in re.findall(r'token_failure=(\w+)',log)) or 'token_failure=shared_' in log:raise RuntimeError('candidate rejected continuation; preserve state')
    if v['vm']['operand']==0x80010d03 and v['vm']['depth']==0:
     print('PLAYER MAP REACHED',flush=True);break
    if v['vm']['operand']==0x80016507:
     print('KNOWN DEFEAT DIALOGUE: inspect composed image then normal input',flush=True);break
    if v['vm']['operand']==0x80011d56 and v['reaction_menu']==[11,0,0]:
     for _ in range(3):
      q('press',{'buttons':65535,'frames':8});time.sleep(.35);q('press',{'buttons':65471,'frames':1});time.sleep(.5)
     q('press',{'buttons':57343,'frames':1});time.sleep(.5);defense=save(f'{prefix}-defense-{count:03}')
     if defense['selected_actions'][1]!=252:raise RuntimeError('Defense not selected; stop before combat')
     q('press',{'buttons':65535,'frames':8});time.sleep(.35);q('press',{'buttons':button,'frames':1});time.sleep(4)
    if time.monotonic()-start>900:raise RuntimeError('one phase observation limit; preserved exact last state')
   continue
  if a.get('command')=='savestate' and a.get('arguments',{}).get('op')=='load':raise ValueError('no reload in natural continuation')
  print(json.dumps(q(a['command'],a.get('arguments',{}))),flush=True)
  if a['command']=='quit':break
finally:
 try:child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
 except BrokenPipeError:pass
 try:print(child.communicate(timeout=20)[0],flush=True)
 except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
