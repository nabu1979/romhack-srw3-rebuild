#!/usr/bin/env python3
"""One fixed ordinary SFC exchange through normal UI controls and composed images."""
from pathlib import Path
import argparse,hashlib,json,os,re,socket,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
BINARY_SHA='5e232aec923af952aa8a12df7685cacede7d13e90d210169e016dd7d18d268df'
QEMU_SHA='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
STATE_SHA='e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421'
FIXTURE_SHA='79d2adc7a24d7d900a9062836bc03919103641075c2c17cf217ddbb9ad3553e7'
AUDIT=re.compile(r'^\[srw-visual-scope\] begin=(\d+) normal_end=(\d+) cancel=(\d+)$',re.M)
PUB=re.compile(r'^SRW_SFC_OWNED published direction=(\d+) flags=(\d+) damage=(\d+); original stores/commit follow$',re.M)
DONE='SRW_SFC_OWNED original commit tail complete; single-use terminal; save/rewind blocked'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Generous QEMU polling limits are functional timeouts, not a performance assertion.
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--binary',type=Path,required=True);ap.add_argument('--run',type=Path,required=True);ap.add_argument('--port',type=int,required=True);ap.add_argument('--square',action='store_true');a=ap.parse_args()
 binary=a.binary.resolve();run=a.run.absolute();state=ROOT/'private/run014/saves/openbios/state_8013C000_slot07.pst';fixture=ROOT/'private/owned-fixtures-v1/ordinary_hits.rng'
 if ROOT/'private' not in run.resolve().parents or run!=run.resolve() or run.exists():raise ValueError('absent separate private run required')
 if sha(binary)!=BINARY_SHA or sha(state)!=STATE_SHA or sha(fixture)!=FIXTURE_SHA:raise ValueError('input identity mismatch')
 with socket.socket() as probe:probe.bind(('127.0.0.1',a.port))
 saves=run/'saves/openbios';saves.mkdir(parents=True);(saves/state.name).write_bytes(state.read_bytes())
 env=os.environ.copy()
 for key in ['PSX_SRW_VISUAL_CPU_PROFILE','PSX_SRW_VISUAL_IRQ_COST','SRW_SFC_OWNED_LETHAL_TRIAL']:env.pop(key,None)
 env.update(LD_LIBRARY_PATH=str(ROOT/'private/bullseye-target-root/usr/lib/aarch64-linux-gnu')+':'+str(ROOT/'private/bullseye-target-root/lib/aarch64-linux-gnu'),SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',PSX_OVERLAY_AUTOCOMPILE_OFF='1',PSX_SRW_VISUAL_SCOPE_AUDIT='1',
 SRW_SFC_OWNED_TRIAL='fixture-v1',SRW_SFC_OWNED_ROM=str(ROOT/'private/sfc-source/srw3-original.sfc'),SRW_SFC_OWNED_BOOT=str(ROOT/'private/project/disc/SLPS_025.30'),SRW_SFC_OWNED_RNG_FIXTURE=str(fixture))
 qemu=ROOT/'private/qemu-user-root/usr/bin/qemu-aarch64'
 if sha(qemu)!=QEMU_SHA:raise ValueError('official QEMU identity changed')
 command=[str(qemu),'-L',str(ROOT/'private/bullseye-target-root'),str(binary),'--renderer','software','--game',str(ROOT/'private/project/game.toml'),'--bios',str(ROOT/'psxrecomp/bios/openbios.bin'),'--disc',str(ROOT/'private/decoded/SRW3_UI_20261013.cue'),'--memcard-dir',str(run/'saves'),'--debug-port',str(a.port)]
 result={'schema':'srw-owned-visual-arm64-trial-v1','qemu_sha256':QEMU_SHA,'architecture':'aarch64 under official QEMU','binary_sha256':BINARY_SHA,'state_sha256':STATE_SHA,'fixture_sha256':FIXTURE_SHA,'square':a.square,'command_names':[]}
 def logtext():return (run/'runtime.log').read_text(errors='replace')
 def audit():
  vals=AUDIT.findall(logtext());return list(map(int,vals[-1])) if vals else [0,0,0]
 def query(cmd,**args):
  if cmd not in ['savestate','press','present_shot','present_shot_seq','quit']:raise ValueError('outside fixed normal-control allowlist')
  result['command_names'].append(cmd)
  with socket.create_connection(('127.0.0.1',a.port),timeout=3) as s:
   s.settimeout(10);s.sendall((json.dumps(dict(id=1,cmd=cmd,**args))+'\n').encode());data=b''
   while len(data)<8192:
    q=s.recv(8192-len(data))
    if not q:break
    data+=q
    try:return json.loads(data)
    except json.JSONDecodeError:pass
   raise RuntimeError('bounded response missing')
 def snapshot(name):
  old=query('present_shot_seq');r=query('present_shot',path=str(run/name))
  if r.get('staged') is not True:raise RuntimeError('present request not staged')
  deadline=time.monotonic()+30
  while time.monotonic()<deadline:
   time.sleep(.1);r=query('present_shot_seq')
   if r.get('wrote')==1 and r.get('seq',0)>old.get('seq',0):return r
  raise RuntimeError('present request did not complete')
 p=None;failed=None
 with (run/'runtime.log').open('w') as log:
  try:
   p=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT)
   deadline=time.monotonic()+120
   while time.monotonic()<deadline:
    if p.poll() is not None:raise RuntimeError('early exit')
    try:
     with socket.create_connection(('127.0.0.1',a.port),timeout=1):pass
     break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('control endpoint unavailable')
   if query('savestate',op='load',slot=7).get('ok') is not True:raise RuntimeError('load unconfirmed')
   time.sleep(2);result['before_present']=snapshot('before-present.png')
   if query('press',buttons=32767 if a.square else 57343,frames=1).get('ok') is not True:raise RuntimeError('input unconfirmed')
   result['press_monotonic']=time.monotonic();print('pressed',a.square,flush=True)
   deadline=time.monotonic()+240
   while time.monotonic()<deadline:
    if p.poll() is not None:raise RuntimeError('exit before exchange')
    if a.square:
     c=audit()
     if c==[1,0,0]:break
     if c[1] or c[2]:raise RuntimeError('scope ended before hold observation')
    elif len(PUB.findall(logtext()))==2:break
    time.sleep(.05)
   else:raise RuntimeError('feature admission/publication missing')
   if a.square:
    result['begin_observed_monotonic']=time.monotonic();old=query('present_shot_seq');stage=query('present_shot',path=str(run/'after-present.png'))
    if stage.get('staged') is not True or stage.get('seq')!=old['seq']:raise RuntimeError('active stage failed')
    time.sleep(.1);held=query('present_shot_seq');result['held_present']=held;result['held_scope']=audit()
    if held.get('seq')!=old['seq'] or audit()!=[1,0,0]:raise RuntimeError('presentation hold not demonstrated')
    result['pending_observed']=True;print('held',held['seq'],flush=True)
   else:
    result['animation_present']=snapshot('animation-present.png')
    if audit()!=[0,0,0]:raise RuntimeError('unexpected scope without Square')
   deadline=time.monotonic()+600
   while time.monotonic()<deadline:
    if p.poll() is not None:raise RuntimeError('exit before normal commit')
    done=logtext().count(DONE)==1
    if a.square:
     c=audit()
     if c[2]:raise RuntimeError('visual scope cancelled')
     r=query('present_shot_seq')
     if done and c==[1,1,0] and r.get('wrote')==1 and r.get('seq',0)>old['seq']:
      result['resumed_present']=r;result['resume_observed_monotonic']=time.monotonic();break
    elif done:break
    time.sleep(.1)
   else:raise RuntimeError('normal completion absent')
   result['commit_complete_observed']=True;print('commit complete',audit(),flush=True)
   if not a.square:result['after_present']=snapshot('after-present.png')
   time.sleep(45);result['completion_present']=snapshot('completed-present.png')
  except Exception as e:
   failed=type(e).__name__+': '+str(e);result['failure']=failed;print('failure',failed,flush=True)
  finally:
   if p is not None and p.poll() is None:
    try:result['quit_ack']=query('quit')
    except (OSError,RuntimeError):result['quit_ack_unavailable']=True
    try:p.wait(timeout=10)
    except subprocess.TimeoutExpired:
     result['forced_termination']=True;p.terminate()
     try:p.wait(timeout=10)
     except subprocess.TimeoutExpired:p.kill();p.wait()
   result['exit_code']=p.returncode if p else None;text=logtext();result['scope']=audit()
   result['publications']=[list(map(int,x)) for x in PUB.findall(text)];result['commit_completions']=text.count(DONE)
   result['owned_rejection']='SRW_SFC_OWNED rejected' in text
   result['wait_applications']=[int(x) for x in re.findall(r'^\[srw-visual-wait\] applications=(\d+)$',text,re.M)]
   result['source_state_unchanged']=sha(state)==STATE_SHA;result['source_binary_unchanged']=sha(binary)==BINARY_SHA;result['source_fixture_unchanged']=sha(fixture)==FIXTURE_SHA
   result['sfc_finish_before_visual_end']=not a.square or (text.find(DONE)>=0 and text.find(DONE)<text.find('[srw-visual-scope] begin=1 normal_end=1 cancel=0'))
   expected_scope=[1,1,0] if a.square else [0,0,0]
   result['success']=failed is None and result['exit_code']==0 and result['scope']==expected_scope and result['publications']==[[0,3,325],[1,2,357]] and result['commit_completions']==1 and not result['owned_rejection'] and result['sfc_finish_before_visual_end'] and all(result[n] for n in ['source_state_unchanged','source_binary_unchanged','source_fixture_unchanged']) and not result.get('forced_termination')
   if a.square:result['success']=result['success'] and result.get('pending_observed') and len(result['wait_applications'])==1 and result['wait_applications'][0]>0
   (run/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('result',json.dumps({k:result[k] for k in ['success','exit_code','scope','publications','commit_completions','wait_applications']}),flush=True)
 if not result['success']:raise SystemExit(1)
if __name__=='__main__':main()
