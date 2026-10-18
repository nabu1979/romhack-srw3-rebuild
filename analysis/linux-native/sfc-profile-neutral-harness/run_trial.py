#!/usr/bin/env python3
"""One copied-state neutral-profile trial; ordinary input/display/card UI only.

No game execution unless explicitly invoked. No new license grant.
"""
from pathlib import Path
import argparse,hashlib,json,math,os,re,socket,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
PROFILES={
 'rifle_fixture_v3':{'state':'private/gundam-fresh-phase001/saves/openbios/state_8013C000_slot10.pst','slot':10,'state_sha':'21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7','wire':'private/owned-fixtures-v1/ordinary_hits.rng','wire_sha':'79d2adc7a24d7d900a9062836bc03919103641075c2c17cf217ddbb9ad3553e7','automatic_circle':True},
 'gm_saber_initial_nonlethal_v1':{'state':'private/run014/saves/openbios/state_8013C000_slot07.pst','slot':7,'state_sha':'e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421','wire':'private/lethal-fixtures-v3/miss_ordinary_then_miss_critical.rng','wire_sha':'6a086f38afeedf2bf78067114eb3f8081400042e05c88b0e74aef2954a5d5266','automatic_circle':False},
}
BINARY_SHA='786b936dd2c80732a210d513894d8f027ce116fcc43a5699c4e76af64e04b259'
GAME='private/project/game-rifle-static-v1.toml'
GAME_SHA='5c7a46622b3054d13ec635fdc381cb32ddbb46916c2835ceaf924cbb53ceac86'
ROM='private/sfc-source/srw3-original.sfc';BOOT='private/project/disc/SLPS_025.30'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(ok,why):
 if not ok:raise ValueError(why)
def environment(profile,base):
 require(profile in PROFILES,'unknown fixed profile')
 env={k:v for k,v in base.items() if not k.startswith(('SRW_SFC_','PSX_SRW_VISUAL_'))}
 env.update(SRW_SFC_PROFILE=profile,SRW_SFC_PROFILE_TEST_BOOTSTRAP='explicit_ring_once_v1',SRW_SFC_PROFILE_OUTCOME_AUDIT='1',SRW_SFC_CARD_BRIDGE='ordinary_sys_v1',SRW_SFC_OWNED_ROM=str(ROOT/ROM),SRW_SFC_OWNED_BOOT=str(ROOT/BOOT),SRW_SFC_OWNED_RNG_FIXTURE=str(ROOT/PROFILES[profile]['wire']),LD_LIBRARY_PATH=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',PSX_OVERLAY_AUTOCOMPILE_OFF='1')
 return env

def lifecycle(text):
 patterns={
 'boots':r'^SRW_SFC_SESSION outcome=boot boot=1 publication=0 completed=0$',
 'publications':r'^SRW_SFC_SESSION outcome=publication boot=1 publication=1 completed=0$',
 'completed':r'^SRW_SFC_SESSION outcome=completed boot=1 publication=1 completed=1$',
 'admissions':r'^SRW_SFC_PROFILE outcome=admitted admitted=1 cleanup_completed=0$',
 'cleanups':r'^SRW_SFC_PROFILE outcome=cleanup-completed admitted=1 cleanup_completed=1$',
 }
 result={k:len(re.findall(p,text,re.M)) for k,p in patterns.items()}
 result['rejected']=bool(re.search(r'^SRW_SFC_\w+ rejected\b',text,re.M))
 # Other numeric event variants cannot count as success and are classified.
 known=sum(result[k] for k in patterns)
 all_events=len(re.findall(r'^SRW_SFC_(?:PROFILE|SESSION) outcome=',text,re.M))
 result['unexpected_host_events']=all_events!=known or any(result[k]>1 for k in patterns)
 result['one_complete']=not result['rejected'] and not result['unexpected_host_events'] and all(result[k]==1 for k in patterns)
 result['card_counts']={k:len(re.findall(r'^SRW_SFC_CARD outcome='+k+r'\b',text,re.M)) for k in ('save_completed','load_completed','load_cancelled')}
 card_lines=re.findall(r'^SRW_SFC_CARD outcome=.*$',text,re.M)
 result['card_assertions_valid']=all(re.fullmatch(r'SRW_SFC_CARD outcome=(?:save_completed|load_completed|load_cancelled) boot=1 publication=1 completed=1 save=[0-9]+ load=[0-9]+ cancel=[0-9]+ ring_unchanged=1',line) for line in card_lines)
 return result

def action(value):
 require(isinstance(value,dict) and isinstance(value.get('cmd'),str),'JSON action object required')
 cmd=value['cmd']
 if cmd=='press':
  require(set(value)=={'cmd','buttons','frames'},'press fields')
  require(type(value['buttons']) is int and type(value['frames']) is int and 0<=value['buttons']<=65535 and 1<=value['frames']<=10,'bounded press')
 elif cmd=='shot':
  require(set(value)=={'cmd','name'} and isinstance(value['name'],str),'shot fields')
  require(Path(value['name']).name==value['name'] and value['name'].endswith('.png'),'image basename')
 elif cmd=='wait':
  require(set(value)=={'cmd','seconds'} and type(value['seconds']) in (int,float) and math.isfinite(value['seconds']) and 0<=value['seconds']<=60,'bounded wait')
 else:require(cmd in ('await_cleanup','finish') and set(value)=={'cmd'},'ordinary control only; no reload/reboot')
 return value

def inputs(args):
 require(args.profile in PROFILES,'fixed profile');p=PROFILES[args.profile]
 binary=args.binary.resolve();run=args.run.absolute();cards=args.cards.resolve()
 require(run==run.resolve() and ROOT/'private' in run.parents and not run.exists() and run.parent.is_dir(),'new private run directory')
 require(cards.is_dir() and cards!=run and run not in cards.parents,'existing separate original cards required')
 bv=json.loads((binary.parent/'build-validation.json').read_text())
 require(bv['schema']=='neutral-profile-native-build-validation-v1' and bv['fresh_host_tus']==31 and bv['old_host_tus_removed']==21 and bv['compiled']==39 and bv['linked']==480 and bv['inputs_unchanged'],'verified neutral build required')
 require(bv['binary_sha256']==BINARY_SHA and sha(binary)==BINARY_SHA,'fixed neutral-v1 binary identity')
 state=ROOT/p['state'];wire=ROOT/p['wire'];game=ROOT/GAME
 require(sha(state)==p['state_sha'] and sha(wire)==p['wire_sha'] and sha(game)==GAME_SHA,'fixed state/wire/static config identity')
 protected={str(x):sha(x) for x in (binary,state,wire,game,ROOT/ROM,ROOT/BOOT)}
 for name in ('card1.mcd','card2.mcd'):
  path=cards/name;require(path.is_file() and path.stat().st_size==131072,'both existing 128KiB seed cards required');protected[str(path)]=sha(path)
 require(type(args.port) is int and 1024<=args.port<=65535,'control port')
 return binary,run,cards,state,wire,game,protected

def execute(args):
 binary,run,cards,state,wire,game,protected=inputs(args);profile=PROFILES[args.profile]
 if args.verify_only:return {'schema':'neutral-harness-input-preflight-v1','profile':args.profile,'input_identities_verified':True,'source_cards_present':2,'output_written':False,'game_execution':False}
 with socket.socket() as port:port.bind(('127.0.0.1',args.port))
 saves=run/'saves/openbios';saves.mkdir(parents=True)
 # Only new private copies are writable. Preserve cached-TOC-compatible source
 # card pair supplied by the parent; never silently create empty cards here.
 for source,target in [(state,saves/state.name),*((cards/name,run/'saves'/name) for name in ('card1.mcd','card2.mcd'))]:
  data=source.read_bytes()
  with target.open('xb') as f:f.write(data)
  require(sha(target)==protected[str(source)],'private copy readback')
 require(all(sha(p)==h for p,h in protected.items()),'source changed before launch')
 command=[str(binary),'--renderer','software','--game',str(game),'--bios',str(ROOT/'psxrecomp/bios/openbios.bin'),'--disc',str(ROOT/'private/decoded/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(args.port)]
 result={'schema':'neutral-profile-native-trial-v1','profile':args.profile,'binary_sha256':protected[str(binary)],'source_state_sha256':protected[str(state)],'expected_accepted_buffer_sha256':profile['state_sha'],'accepted_buffer_hash_observed_by_harness':False,'source_file_hash_is_not_load_success':True,'wire_sha256':protected[str(wire)],'initial_restore_requests':0,'requests':[],'controls':[],'source_cards':{n:protected[str(cards/n)] for n in ('card1.mcd','card2.mcd')},'source_inputs':protected,'game_config_sha256':GAME_SHA}
 def query(cmd,**fields):
  require(cmd in ('savestate','press','present_shot','present_shot_seq','quit'),'normal request allowlist')
  if cmd=='savestate':
   require(result['initial_restore_requests']==0 and fields=={'op':'load','slot':profile['slot']},'one initial restore only');result['initial_restore_requests']+=1
  req=dict(id=1,cmd=cmd,**fields);result['requests'].append(req)
  with socket.create_connection(('127.0.0.1',args.port),timeout=3) as sock:
   sock.settimeout(10);sock.sendall((json.dumps(req)+'\n').encode());data=b''
   while len(data)<8192:
    block=sock.recv(8192-len(data))
    if not block:break
    data+=block
    try:return json.loads(data)
    except json.JSONDecodeError:pass
   raise RuntimeError('bounded control response unavailable')
 def snapshot(name):
  require(Path(name).name==name and name.endswith('.png') and not (run/name).exists(),'new screenshot basename')
  previous=query('present_shot_seq');response=query('present_shot',path=str(run/name));require(response.get('staged') is True,'screen staging')
  end=time.monotonic()+15
  while time.monotonic()<end:
   time.sleep(.1);response=query('present_shot_seq')
   if response.get('wrote')==1 and response.get('seq',0)>previous.get('seq',0):return response
  raise RuntimeError('screen output timed out')
 def text():return (run/'runtime.log').read_text(errors='replace')
 def healthy():
  require(process.poll() is None,'runtime exited');status=lifecycle(text());require(not status['rejected'] and not status['unexpected_host_events'],'strict native guard/lifecycle rejection');return status
 def press(buttons,frames):
  require(query('press',buttons=buttons,frames=frames).get('ok') is True,'normal press acknowledgement');time.sleep(.5)
 def await_cleanup():
  end=time.monotonic()+120
  while time.monotonic()<end:
   status=healthy()
   if status['one_complete']:return status
   time.sleep(.1)
  raise RuntimeError('one complete battle was not observed within acceptance window')
 process=None;failure=None;cleanup_seen=False
 with (run/'runtime.log').open('x') as log:
  try:
   process=subprocess.Popen(command,env=environment(args.profile,os.environ),stdout=log,stderr=subprocess.STDOUT);end=time.monotonic()+40
   while time.monotonic()<end:
    healthy()
    try:
     with socket.create_connection(('127.0.0.1',args.port),timeout=1):pass
     break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('control endpoint unavailable')
   require(query('savestate',op='load',slot=profile['slot']).get('ok') is True,'initial load request acknowledgement');result['initial_load_request_acknowledged']=True
   time.sleep(2);result['initial_screen']=snapshot('initial.png')
   if profile['automatic_circle']:
    result['controls'].append({'cmd':'press','buttons':57343,'frames':1,'phase':'fixed-rifle-confirm'});press(57343,1);await_cleanup();cleanup_seen=True;snapshot('cleanup.png')
   else:print('INITIAL FIXTURE READY: use normal weapon menu, choose beam saber, return to counter prompt, confirm; then await_cleanup.',flush=True)
   print('ORDINARY CARD INPUT READY' if cleanup_seen else 'SABER SELECTION INPUT READY',flush=True)
   for line in sys.stdin:
    item=action(json.loads(line));result['controls'].append(dict(item,phase='ordinary-card' if cleanup_seen else 'saber-selection'))
    cmd=item['cmd'];status=healthy()
    if cmd=='finish':break
    if cmd=='wait':time.sleep(item['seconds']);print('WAIT DONE',flush=True);continue
    if cmd=='shot':print(json.dumps(snapshot(item['name'])),flush=True);continue
    if cmd=='await_cleanup':
     require(not cleanup_seen,'cleanup already acknowledged');await_cleanup();cleanup_seen=True;snapshot('cleanup.png');print('ONE CLEANUP COMPLETE; ORDINARY CARD INPUT READY',flush=True);continue
    require(cleanup_seen or status['admissions']==0,'battle started: await_cleanup before more controls')
    press(item['buttons'],item['frames']);print('PRESS ACKNOWLEDGED; release interval elapsed',flush=True)
   result['cleanup_acknowledged_before_card_controls']=cleanup_seen
  except Exception as error:failure=type(error).__name__+': '+str(error);result['failure']=failure;print(failure,flush=True)
  finally:
   if process is not None and process.poll() is None:
    try:result['quit_ack']=query('quit')
    except (OSError,RuntimeError,ValueError):result['quit_ack_unavailable']=True
    try:process.wait(timeout=10)
    except subprocess.TimeoutExpired:
     result['forced_termination']=True;process.terminate()
     try:process.wait(timeout=10)
     except subprocess.TimeoutExpired:process.kill();process.wait()
   result['exit_code']=process.returncode if process else None;result['lifecycle']=lifecycle(text())
   result['source_inputs_unchanged']=all(sha(p)==h for p,h in protected.items())
   result['copied_initial_state_unchanged']=sha(saves/state.name)==profile['state_sha']
   result['images']={p.name:sha(p) for p in run.glob('*.png')}
   result['saved_cards']={name:sha(run/'saves'/name) for name in ('card1.mcd','card2.mcd')}
   result['accepted_buffer_receipt_enforced_by_native_admission']=result['lifecycle']['admissions']==1 and not result['lifecycle']['rejected']
   result['battle_success']=failure is None and cleanup_seen and result['exit_code']==0 and result['lifecycle']['one_complete'] and result['initial_restore_requests']==1 and result['source_inputs_unchanged'] and result['copied_initial_state_unchanged'] and not result.get('forced_termination')
   result['same_process_card_roundtrip_host_counts']=result['battle_success'] and result['lifecycle']['card_assertions_valid'] and result['lifecycle']['card_counts']['save_completed']>=1 and result['lifecycle']['card_counts']['load_completed']>=1
   result['required_card_roundtrip']=args.require_card_roundtrip
   result['success']=result['battle_success'] and (not args.require_card_roundtrip or result['same_process_card_roundtrip_host_counts'])
   (run/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('success','exit_code','lifecycle','source_inputs_unchanged')}),flush=True)
 require(result['success'],'native acceptance incomplete; see private result')
 return result

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--run',type=Path,required=True);p.add_argument('--cards',type=Path,required=True);p.add_argument('--port',type=int,required=True);p.add_argument('--verify-only',action='store_true');p.add_argument('--require-card-roundtrip',action='store_true');a=p.parse_args()
 result=execute(a)
 if a.verify_only:print(json.dumps(result,indent=2))
if __name__=='__main__':main()
