#!/usr/bin/env python3
# Private authored ordinary-card test; no new license grant.
import argparse,hashlib,json,os,socket,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise RuntimeError(msg)
p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--run',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--generation',type=int,required=True);p.add_argument('--port',type=int,required=True);p.add_argument('--cards',type=Path,required=True);a=p.parse_args()
binary=a.binary.resolve();run=a.run.absolute();root=a.root.resolve()
require(ROOT/'private' in run.parents and not run.exists(),'new private run required')
require(ROOT/'private' in root.parents and root.is_dir() and (root.stat().st_mode&0o777)==0o700,'existing private root required')
require(a.generation in (1,2),'bounded cold-boot generation')
validation=json.loads((binary.parent/'build-validation.json').read_text())
require(validation.get('schema')=='production-card-runtime-build-v1' and validation.get('ordinary_card_connected') is True and validation.get('inputs_unchanged') is True and validation.get('binary_sha256')==sha(binary),'verified card-only build required')
print(json.dumps(validation)[:1000],flush=True)
protected={str(p):sha(p) for p in [binary,ROOT/'private/project/game-rifle-static-v1.toml',ROOT/'private/project/disc/SLPS_025.30',ROOT/'private/sfc-source/srw3-original.sfc']}
require(protected[str(ROOT/'private/project/disc/SLPS_025.30')]=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','verified BOOT')
require(protected[str(ROOT/'private/sfc-source/srw3-original.sfc')]=='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34','verified SFC')
cards=a.cards.resolve();require(cards.is_dir() and cards!=run,'separate source cards')
source_cards={name:sha(cards/name) for name in ('card1.mcd','card2.mcd')}
expected_card = '268a30d7ff695634036b866df0ee2328acf8e7fb68004945dfd0e717ce89228c' if a.generation==1 else 'd6c19793c71e70a2413cd0c6a3f5cbdb3fbff0503a959bfbfcab60880b5a1fb6'
require(source_cards['card1.mcd']==expected_card,'known generated SYS test card')
run.mkdir();(run/'saves').mkdir()
for name,digest in source_cards.items():
 (run/'saves'/name).write_bytes((cards/name).read_bytes());require(sha(run/'saves'/name)==digest,'card copy readback')
env={k:v for k,v in os.environ.items() if not k.startswith(('SRW_SFC_','PSX_SRW_VISUAL_')) and k!='PSX_LOAD_SLOT'}
env.update(SRW_SFC_CARD_RUNTIME='ordinary_sys_only_v1',SRW_SFC_RUNTIME_MODE='ordinary_card_no_battle_v1',SRW_SFC_BOOT_POLICY='reserve_warmup_plus_one_v1',SRW_SFC_STATE_ROOT=str(root),SRW_SFC_OWNED_ROM=str(ROOT/'private/sfc-source/srw3-original.sfc'),SRW_SFC_OWNED_BOOT=str(ROOT/'private/project/disc/SLPS_025.30'),SRW_SFC_PROFILE_OUTCOME_AUDIT='1',LD_LIBRARY_PATH=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',PSX_OVERLAY_AUTOCOMPILE_OFF='1')
command=[str(binary),'--renderer','software','--game',str(ROOT/'private/project/game-rifle-static-v1.toml'),'--bios',str(ROOT/'psxrecomp/bios/openbios.bin'),'--disc',str(ROOT/'private/decoded/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(a.port)]
result={'schema':'private-production-card-run-v1','expected_generation':a.generation,'binary_sha256':sha(binary),'source_inputs':protected,'requests':[],'controls':[],'initial_restore_requests':0,'existing_cards_copied':True,'source_cards':source_cards,'runtime_started':False}
def query(cmd,**fields):
 require(cmd in ('press','present_shot','present_shot_seq','quit'),'ordinary-card controls')
 q=dict(id=1,cmd=cmd,**fields);result['requests'].append(q)
 with socket.create_connection(('127.0.0.1',a.port),timeout=3) as s:
  s.settimeout(10);s.sendall((json.dumps(q)+'\n').encode());data=b''
  while len(data)<8192:
   chunk=s.recv(8192-len(data))
   if not chunk:break
   data+=chunk
   try:return json.loads(data)
   except json.JSONDecodeError:pass
 raise RuntimeError('no complete response')
def healthy():
 require(proc.poll() is None,'runtime exited')
 require('SRW_SFC_CARD_RUNTIME rejected' not in (run/'runtime.log').read_text(errors='replace'),'runtime rejected')
def shot(name):
 require(Path(name).name==name and name.endswith('.png') and not (run/name).exists(),'new image basename')
 previous=query('present_shot_seq');require(query('present_shot',path=str(run/name)).get('staged') is True,'staging failed')
 end=time.monotonic()+15
 while time.monotonic()<end:
  time.sleep(.1);r=query('present_shot_seq')
  if r.get('wrote')==1 and r.get('seq',0)>previous.get('seq',0):return r
 raise RuntimeError('screenshot timeout')
proc=None;failure=None
with (run/'runtime.log').open('x') as log:
 try:
  proc=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT);result['runtime_started']=True;end=time.monotonic()+40
  while time.monotonic()<end:
   healthy()
   try:
    with socket.create_connection(('127.0.0.1',a.port),timeout=1):pass
    break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('control unavailable')
  print('COLD CARD BOOT READY: title CONTINUE, map menu Save, return title, quit only; no battle or restore.',flush=True)
  for line in sys.stdin:
   x=json.loads(line);healthy();cmd=x['cmd'];result['controls'].append(x)
   if cmd=='finish':break
   if cmd=='wait':require(type(x['seconds']) in (int,float) and 0<=x['seconds']<=60,'bounded wait');time.sleep(x['seconds'])
   elif cmd=='shot':print(json.dumps(shot(x['name'])),flush=True)
   elif cmd=='press':
    require(type(x['buttons']) is int and 0<=x['buttons']<=65535 and type(x['frames']) is int and 1<=x['frames']<=10,'bounded normal card input')
    require(query('press',buttons=x['buttons'],frames=x['frames']).get('ok') is True,'press failed');time.sleep(.5)
   else:raise RuntimeError('not an ordinary card control')
   print('READY',flush=True)
  result['quit_ack']=query('quit');result['exit_code']=proc.wait(timeout=30);require(result['exit_code']==0,'nonzero exit')
 except BaseException as e:
  failure=f'{type(e).__name__}: {e}';result['failure']=failure
  if proc and proc.poll() is None:
   try:result['quit_after_failure']=query('quit');result['exit_code']=proc.wait(timeout=15)
   except Exception as q:result['quit_failure']=str(q)
 finally:
  result['source_inputs_unchanged']=all(sha(Path(p))==s for p,s in protected.items())
  result['host_events']=[s for s in (run/'runtime.log').read_text(errors='replace').splitlines() if s.startswith('SRW_SFC_CARD_RUNTIME')]
  result['source_cards_unchanged']=all(sha(cards/name)==h for name,h in source_cards.items())
  result['card_events']=[line for line in (run/'runtime.log').read_text(errors='replace').splitlines() if line.startswith('SRW_SFC_CARD outcome=')]
  entropy=1 if a.generation==1 else 0
  expected=[f'SRW_SFC_CARD_RUNTIME outcome={event} boot=1 generation={a.generation} entropy_requests={entropy} guest_entries={entry} publication=0 completed=0' for event,entry in [('boot',0),('guest-entry',1),('process-exit',1)]]
  expected_card=['SRW_SFC_CARD outcome=load_completed boot=1 publication=0 completed=0 save=0 load=1 cancel=0 ring_unchanged=1','SRW_SFC_CARD outcome=save_completed boot=1 publication=0 completed=0 save=1 load=1 cancel=0 ring_unchanged=1']
  result['expected_card_lifecycle']=result['card_events']==expected_card
  result['expected_host_lifecycle']=result['host_events']==expected
  if not result['expected_card_lifecycle'] and not failure:failure='card lifecycle mismatch';result['failure']=failure
  if not result['expected_host_lifecycle'] and not failure:failure='host lifecycle mismatch';result['failure']=failure
  (run/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)
if failure:raise SystemExit(1)
