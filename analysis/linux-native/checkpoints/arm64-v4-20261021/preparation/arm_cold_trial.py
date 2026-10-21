"""Interactive isolated ARM/QEMU test using unchanged normal-control allowlist."""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,hashlib,importlib.util,re
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
spec=importlib.util.spec_from_file_location('comparison',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
name=sys.argv[1];assert name.replace('-','').isalnum();run=R/'private'/('arm-cold-'+name);assert not run.exists();port=int(sys.argv[2]);assert 4600<=port<=4699
binary=R/'build/arm64-v4/SRW3_ARM64_v4_private_candidate';bh=hashlib.sha256(binary.read_bytes()).hexdigest()
assert bh=='4d09adebc0d10c71f6b94517568691a63abc610545bfab17be85a46eb7c50d96'
seed=R/'private/arm-hp11-normal/saves/card1.mcd'
seed_hash=hashlib.sha256(seed.read_bytes()).hexdigest()
env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
child=subprocess.Popen([sys.executable,str(C/'launch_arm_seeded.py'),str(binary),str(run),'--port',str(port),'--seed-card1',str(seed)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
first=child.stdout.readline().strip();print(first,flush=True)
if not run.exists() or not (run/'launch.json').exists():
 print(child.communicate(timeout=10)[0],flush=True);raise RuntimeError('seeded launcher preflight rejected; no runtime started')
receipts=[];loads=0

def q(cmd,args=None):
 args=args or {}
 if not isinstance(args,dict) or 'cmd'in args or 'id'in args:raise ValueError('no protocol command override')
 if cmd=='savestate' and args.get('op')!='save':raise ValueError('cold trial never accepts state loads')
 z=control.query(port,cmd,args);receipts.append({'command':cmd,'arguments':args or {},'response':z});(run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n');return z

def check_failure():
 log=(run/'runtime.log').read_text(errors='replace')
 failures=[x for x in re.findall(r'token_failure=(\S+)',log)if x!='none']
 if failures or '[srw-map-fatal]'in log:raise RuntimeError('candidate rejected; preserved checkpoint '+str(failures[-1:]))

def snapshot(name):
 assert name.replace('-','').isalnum();assert q('savestate',{'op':'save','slot':10}).get('ok')
 start=time.monotonic()
 while True:
  time.sleep(.5);st=q('savestate_status')
  if not st.get('pending',True)and st.get('last_ok',False):break
  if time.monotonic()-start>120:raise RuntimeError('snapshot pending; preserve run')
 out=run/(name+'.pst');assert not out.exists();shutil.copy2(run/'saves/openbios/state_8013C000_slot10.pst',out)
 v=m.metrics(m.ram(out),[0,1,6,8,9,10,58,59,60,61,62,63,64,65,66,67,68]);(run/(name+'.json')).write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({'snapshot':name,'vm':v['vm'],'participants':v['current_participants'],'actions':v['selected_actions'],'results':v['result_records'],'HP':{a:x['HP']for a,x in v['actors'].items()}}),flush=True)
try:
 start=time.monotonic()
 while True:
  try:q('savestate_status');break
  except(OSError,RuntimeError):
   if time.monotonic()-start>900:raise RuntimeError('startup endpoint not reached; preserve log')
   time.sleep(2)
 print('READY normal controls; no automatic state load',flush=True)
 for line in sys.stdin:
  a=json.loads(line)
  if a.get('finish'):break
  if 'load_fixture'in a:raise ValueError('cold trial forbids all PST loads')
  if 'snapshot'in a:snapshot(a['snapshot']);check_failure();continue
  check_failure()
  if a.get('command')in ['quit','savestate']:raise ValueError('use finish or approved fixture/snapshot commands')
  print(json.dumps(q(a['command'],a.get('arguments',{}))),flush=True)
finally:
 try:child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
 except BrokenPipeError:pass
 try:print(child.communicate(timeout=30)[0],flush=True)
 except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
 assert hashlib.sha256(binary.read_bytes()).hexdigest()==bh
 assert hashlib.sha256(seed.read_bytes()).hexdigest()==seed_hash
 (run/'trial-end.json').write_text(json.dumps({'launcher_exit':child.returncode,'binary_unchanged':True,'binary_sha256':bh,'fixture_loads':0,'seed_unchanged':True,'seed_sha256':seed_hash,'cold_boot_requested':True,'continue_and_map_success_not_inferred':True})+'\n')
