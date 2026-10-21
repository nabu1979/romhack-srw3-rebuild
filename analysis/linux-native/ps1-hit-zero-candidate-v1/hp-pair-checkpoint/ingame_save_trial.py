"""Bounded normal-UI memory-card test; private run only, no result/RNG edits."""
from pathlib import Path
import sys,subprocess,os,json,time,shutil,importlib.util,hashlib
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'public/recovery-build-20261019'));import control
s=importlib.util.spec_from_file_location('m',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
mode=sys.argv[1];assert mode in ['save','cold'];n=145 if mode=='save'else 146;run=R/f'private/run{n}-v4-ingame-{mode}';port=4400+n;assert not run.exists()
source=R/'private/run144-zero-full-phase-v4/player-map-continued.pst';source_hash=hashlib.sha256(source.read_bytes()).hexdigest();binary=R/'build/runtime-v8-restored/SRW3_UI_b9_continuation_v4_candidate';binary_hash=hashlib.sha256(binary.read_bytes()).hexdigest();assert binary_hash=='7b34ae0cb8df86cc007b91279670af626aa0814daad6f07561e114f46fa2401d'
launcher=R/'public/recovery-build-20261019/launch_trial.py'if mode=='save'else C/'launch_seeded_trial.py'
args=[sys.executable,str(launcher),str(binary),str(run),'--port',str(port)]
if mode=='cold':args+=['--seed-card1',str(R/'private/run145-v4-ingame-save/saves/card1.mcd')]
env=os.environ.copy();env.update(PSX_SRW_NATIVE_SKIP_AUDIT='1',PSX_STARVATION_TIMEOUT_US='60000000')
child=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);print(child.stdout.readline().strip(),flush=True);receipts=[]
def q(c,a=None):
 z=control.query(port,c,a or {});receipts.append({'command':c,'arguments':a or {},'response':z});(run/'normal-control-receipts.json').write_text(json.dumps(receipts,indent=2)+'\n');return z
def save(name):
 assert q('savestate',{'op':'save','slot':10}).get('ok')
 for _ in range(100):
  time.sleep(.1);z=q('savestate_status')
  if not z.get('pending',True)and z.get('last_ok',False):break
 else:raise RuntimeError('snapshot not saved')
 out=run/(name+'.pst');assert not out.exists();shutil.copy2(run/'saves/openbios/state_8013C000_slot10.pst',out);v=m.metrics(m.ram(out),[0,1,6,8,9,10,58,59,60,61,62,63,64,65,66,67,68]);(run/(name+'.json')).write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({'snapshot':name,'vm':v['vm'],'money':v['money'],'HP':{a:x['HP']for a,x in v['actors'].items()}}),flush=True)
try:
 for _ in range(30):
  try:q('savestate_status');break
  except(OSError,RuntimeError):time.sleep(1)
 if mode=='save':
  d=run/'saves/openbios';d.mkdir(exist_ok=True);shutil.copy2(source,d/'state_8013C000_slot06.pst');assert q('savestate',{'op':'load','slot':6}).get('ok');time.sleep(3);q('press',{'buttons':65535,'frames':8});save('initial-map')
 print('READY normal UI only; cold mode never loads PST',flush=True)
 for line in sys.stdin:
  a=json.loads(line)
  if a.get('finish'):break
  if 'snapshot'in a:save(a['snapshot']);continue
  if a.get('command')=='savestate'and a.get('arguments',{}).get('op')=='load':raise ValueError('additional PST load forbidden')
  print(json.dumps(q(a['command'],a.get('arguments',{}))),flush=True)
  if a['command']=='quit':break
finally:
 try:child.stdin.write('{"command":"quit"}\n');child.stdin.flush()
 except BrokenPipeError:pass
 try:print(child.communicate(timeout=20)[0],flush=True)
 except subprocess.TimeoutExpired:child.terminate();print(child.communicate(timeout=10)[0],flush=True)
 assert hashlib.sha256(source.read_bytes()).hexdigest()==source_hash
 assert hashlib.sha256(binary.read_bytes()).hexdigest()==binary_hash
