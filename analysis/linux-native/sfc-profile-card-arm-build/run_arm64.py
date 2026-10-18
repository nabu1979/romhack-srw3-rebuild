#!/usr/bin/env python3
"""Private ARM64/QEMU Session/card trial; normal controls only, no hardware-speed claim."""
from pathlib import Path
import argparse,hashlib,json,os,socket,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
STATE_SHA='21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7'
RNG_SHA='79d2adc7a24d7d900a9062836bc03919103641075c2c17cf217ddbb9ad3553e7'
QEMU_SHA='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
BINARY_SHA='44e661fc733c5ea7c6f292f9f7e0517726af883466c1912519268284fb0a74be'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--binary',type=Path,required=True);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--port',type=int,required=True);ap.add_argument('--static-only',action='store_true');ap.add_argument('--interactive-after-cleanup',action='store_true');ap.add_argument('--cards',type=Path);a=ap.parse_args()
 binary=a.binary.resolve();run=a.run.absolute();state=ROOT/'private/gundam-fresh-phase001/saves/openbios/state_8013C000_slot10.pst';rng=ROOT/'private/owned-fixtures-v1/ordinary_hits.rng'
 bv=json.loads((binary.parent/'build-validation.json').read_text());binary_sha=bv['binary_sha256']
 if bv['schema']!='srw-profile-card-arm64-build-validation-v1' or binary_sha!=BINARY_SHA or sha(binary)!=binary_sha or sha(state)!=STATE_SHA or sha(rng)!=RNG_SHA:raise ValueError('verified inputs required')
 if run!=run.resolve() or ROOT/'private' not in run.parents or run.exists():raise ValueError('new private run only')
 with socket.socket() as s:s.bind(('127.0.0.1',a.port))
 saves=run/'saves/openbios';saves.mkdir(parents=True);(saves/state.name).write_bytes(state.read_bytes())
 source_cards={}
 if a.cards:
  card_source=a.cards.resolve()
  for n in ('card1.mcd','card2.mcd'):
   data=(card_source/n).read_bytes()
   if len(data)!=131072:raise ValueError('128KiB card seed required')
   source_cards[n]=sha(card_source/n);(run/'saves'/n).write_bytes(data)
 env={k:v for k,v in os.environ.items() if not k.startswith(('SRW_SFC_','PSX_SRW_VISUAL_'))}
 env.update(SRW_SFC_CARD_BRIDGE='ordinary_sys_v1',SRW_SFC_PROFILE_TEST_BOOTSTRAP='explicit_ring_once_v1',LD_LIBRARY_PATH=str(ROOT/'private/bullseye-target-root/usr/lib/aarch64-linux-gnu')+':'+str(ROOT/'private/bullseye-target-root/lib/aarch64-linux-gnu'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',PSX_OVERLAY_AUTOCOMPILE_OFF='1',SRW_SFC_GUNDAM_RIFLE_TRIAL='player_first_rifle_nonlethal_fixture_v1',SRW_SFC_RIFLE_OUTCOME_AUDIT='1',SRW_SFC_OWNED_ROM=str(ROOT/'private/sfc-source/srw3-original.sfc'),SRW_SFC_OWNED_BOOT=str(ROOT/'private/project/disc/SLPS_025.30'),SRW_SFC_OWNED_RNG_FIXTURE=str(rng))
 game=ROOT/'private/project'/('game-rifle-static-v1.toml' if a.static_only else 'game.toml')
 game_sha='5c7a46622b3054d13ec635fdc381cb32ddbb46916c2835ceaf924cbb53ceac86' if a.static_only else '0ace8bb38b609453a88359c6e97e650c52e7116187d252b613cd2119aebc041b'
 if sha(game)!=game_sha:raise ValueError('game config identity')
 qemu=ROOT/'private/qemu-user-root/usr/bin/qemu-aarch64'
 if sha(qemu)!=QEMU_SHA:raise ValueError('official QEMU identity changed')
 (run/'home').mkdir();env['HOME']=str(run/'home')
 command=[str(qemu),'-L',str(ROOT/'private/bullseye-target-root'),str(binary),'--renderer','software','--game',str(game),'--bios',str(ROOT/'psxrecomp/bios/openbios.bin'),'--disc',str(ROOT/'private/decoded/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(a.port)]
 result={'schema':'srw-profile-card-arm64-trial-v1','qemu_sha256':QEMU_SHA,'architecture':'aarch64 under official QEMU user mode','hardware_performance_measured':False,'binary_sha256':binary_sha,'state_sha256':STATE_SHA,'rng_fixture_sha256':RNG_SHA,'requests':[],'static_only':a.static_only,'game_config_sha256':game_sha}
 result['seed_cards']=source_cards
 tracked=[binary,state,rng,game,qemu,ROOT/'private/sfc-source/srw3-original.sfc',ROOT/'private/project/disc/SLPS_025.30',ROOT/'psxrecomp/bios/openbios.bin',ROOT/'private/decoded/SRW3_UI_20261013.cue']
 tracked+=list((ROOT/'private/decoded').glob('*.bin'))+list((ROOT/'private/decoded').glob('*.BIN'))
 protected={str(p):sha(p) for p in tracked}
 result['protected_input_hashes']=protected
 result['host_stage_seconds']={};launch_started=time.monotonic()
 def query(cmd,**args):
  if cmd not in ('savestate','press','present_shot','present_shot_seq','quit'):raise ValueError('outside normal-control scope')
  q=dict(id=1,cmd=cmd,**args);result['requests'].append(q)
  with socket.create_connection(('127.0.0.1',a.port),timeout=3) as s:
   s.settimeout(10);s.sendall((json.dumps(q)+'\n').encode());data=b''
   while len(data)<8192:
    part=s.recv(8192-len(data))
    if not part:break
    data+=part
    try:return json.loads(data)
    except json.JSONDecodeError:pass
   raise RuntimeError('missing bounded response')
 def snapshot(name):
  old=query('present_shot_seq');r=query('present_shot',path=str(run/name))
  if r.get('staged') is not True:raise RuntimeError('image staging failed')
  end=time.monotonic()+90
  while time.monotonic()<end:
   time.sleep(.1);r=query('present_shot_seq')
   if r.get('wrote')==1 and r.get('seq',0)>old.get('seq',0):return r
  raise RuntimeError('image not written')
 def logtext():return (run/'runtime.log').read_text(errors='replace')
 p=None;failure=None
 with (run/'runtime.log').open('w') as log:
  try:
   p=subprocess.Popen(command,cwd=binary.parent,env=env,stdout=log,stderr=subprocess.STDOUT);end=time.monotonic()+240
   while time.monotonic()<end:
    if p.poll() is not None:raise RuntimeError('early process exit')
    try:
     with socket.create_connection(('127.0.0.1',a.port),timeout=1):pass
     break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('control unavailable')
   result['host_stage_seconds']['endpoint']=time.monotonic()-launch_started
   if query('savestate',op='load',slot=10).get('ok') is not True:raise RuntimeError('load not accepted')
   time.sleep(2);result['before']=snapshot('before.png')
   if query('press',buttons=57343,frames=1).get('ok') is not True:raise RuntimeError('Circle not accepted')
   start=time.monotonic();end=start+900;result['pressed']=True
   while time.monotonic()<end:
    text=logtext()
    if p.poll() is not None:raise RuntimeError('process exited before cleanup')
    if 'SRW_SFC_RIFLE rejected' in text:raise RuntimeError('strict runtime guard rejected')
    if 'SRW_SFC_RIFLE outcome=cleanup-completed admitted=1 cleanup_completed=1' in text:break
    time.sleep(.1)
   else:raise RuntimeError('cleanup not completed within trial window')
   result['elapsed_to_cleanup_seconds']=time.monotonic()-start
   result['host_stage_seconds']['cleanup']=time.monotonic()-launch_started
   result['after']=snapshot('after.png');time.sleep(2);result['completed']=snapshot('completed.png')
   if a.interactive_after_cleanup:
    print('CLEANUP COMPLETE; ordinary-control input ready',flush=True)
    import sys
    for line in sys.stdin:
     req=json.loads(line);op=req.pop('cmd')
     if op=='finish':break
     if op=='wait':
      seconds=float(req['seconds'])
      if not 0<=seconds<=60:raise ValueError('bounded wait')
      time.sleep(seconds);print('WAIT DONE',flush=True);continue
     if op=='shot':
      name=req['name']
      if Path(name).name!=name or not name.endswith('.png'):raise ValueError('image basename')
      print(json.dumps(snapshot(name)),flush=True);continue
     if op!='press':raise ValueError('ordinary button input only')
     buttons=int(req['buttons']);frames=int(req['frames'])
     if not 0<=buttons<=65535 or not 1<=frames<=10:raise ValueError('bounded press')
     print(json.dumps(query('press',buttons=buttons,frames=frames)),flush=True)
  except Exception as e:failure=type(e).__name__+': '+str(e);result['failure']=failure;print(failure,flush=True)
  finally:
   if p is not None and p.poll() is None:
    try:result['quit_ack']=query('quit')
    except (OSError,RuntimeError):result['quit_ack_unavailable']=True
    try:p.wait(timeout=30)
    except subprocess.TimeoutExpired:
     result['forced_termination']=True;p.terminate()
     try:p.wait(timeout=10)
     except subprocess.TimeoutExpired:p.kill();p.wait()
   result['exit_code']=p.returncode if p else None;text=logtext()
   result['admissions']=text.count('SRW_SFC_RIFLE outcome=admitted admitted=1 cleanup_completed=0')
   result['cleanups']=text.count('SRW_SFC_RIFLE outcome=cleanup-completed admitted=1 cleanup_completed=1')
   result['rejected']='SRW_SFC_RIFLE rejected' in text or 'SRW_SFC_CARD rejected' in text
   result['inputs_unchanged']=sha(state)==STATE_SHA and sha(binary)==binary_sha and sha(rng)==RNG_SHA and sha(game)==game_sha
   result['seed_cards_unchanged']=not a.cards or all(sha(card_source/n)==h for n,h in source_cards.items())
   result['protected_inputs_unchanged']=all(sha(Path(p))==h for p,h in protected.items())
   result['session_events']=[line for line in text.splitlines() if line.startswith(('SRW_SFC_SESSION outcome=','SRW_SFC_CARD outcome='))]
   result['bootstrap_count']=text.count('SRW_SFC_SESSION outcome=boot boot=1 publication=0 completed=0')
   result['publication_count']=text.count('SRW_SFC_SESSION outcome=publication boot=1 publication=1 completed=0')
   result['save_completions']=text.count('SRW_SFC_CARD outcome=save_completed ')
   result['load_completions']=text.count('SRW_SFC_CARD outcome=load_completed ')
   result['snapshot_load_count']=sum(q['cmd']=='savestate' for q in result['requests'])
   result['expected_final_card_event']='SRW_SFC_CARD outcome=load_completed boot=1 publication=1 completed=1 save=1 load=1 cancel=0 ring_unchanged=1' in text
   result['images']={p.name:sha(p) for p in run.glob('*.png')}
   result['success']=failure is None and result['exit_code']==0 and result['admissions']==1 and result['cleanups']==1 and not result['rejected'] and result['inputs_unchanged'] and result['seed_cards_unchanged'] and not result.get('forced_termination')
   result['success']=result['success'] and result['protected_inputs_unchanged'] and result['bootstrap_count']==1 and result['publication_count']==1 and result['save_completions']==1 and result['load_completions']==1 and result['snapshot_load_count']==1 and result['expected_final_card_event']
   (run/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('success','exit_code','admissions','cleanups','rejected')}),flush=True)
 if not result['success']:raise SystemExit(1)
if __name__=='__main__':main()
