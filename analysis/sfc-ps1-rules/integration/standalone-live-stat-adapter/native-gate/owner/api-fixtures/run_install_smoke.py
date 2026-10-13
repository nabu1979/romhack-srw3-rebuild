#!/usr/bin/env python3
import hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
import run_fixtures as F
HERE=Path(__file__).resolve().parent
root=HERE/sys.argv[1]
F.require(root.resolve().is_relative_to(HERE)and not root.exists(),'fresh local output needed');root.mkdir()
protected={str(p):F.sha(p)for p in F.PINS};F.require(protected=={str(p):v for p,v in F.PINS.items()},'official pins')
protected.update({str(p):F.sha(p)for p in F.PRIVATE.rglob('*.mcd')if not p.is_relative_to(HERE)})
for name in ('owner_observer.lua','owner_manifest.lua'):shutil.copyfile(HERE.parent/name,root/name)
source={name:F.sha(root/name)for name in ('owner_observer.lua','owner_manifest.lua')}
source['install_smoke.lua']=F.sha(HERE/'install_smoke.lua')
env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),XDG_CACHE_HOME=str(root/'cache'),XDG_DATA_HOME=str(root/'data'),FIXTURE_RUN=str(root),LD_LIBRARY_PATH=str(F.APP/'usr/lib'),MALLOC_ARENA_MAX='2')
for k in('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME'):Path(env[k]).mkdir()
cmd=[str(F.APP/'AppRun'),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(root),'-memcard1',str(root/'new-card1.mcd'),'-memcard2',str(root/'new-card2.mcd'),'-bios',str(F.APP/'usr/share/pcsx-redux/resources/openbios.bin'),'-exec','dofile('+json.dumps(str(HERE/'install_smoke.lua'))+')']
F.dump(root/'command.json',{'argv':cmd,'launch_paused':True,'source_sha256':source});F.dump(root/'protected-before.json',protected)
t=time.monotonic();timeout=False
with(root/'runtime.log').open('xb')as out:
 proc=subprocess.Popen(cmd,cwd=root,env=env,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,preexec_fn=F.limits)
 try:rc=proc.wait(timeout=20)
 except subprocess.TimeoutExpired:
  timeout=True;proc.terminate()
  try:rc=proc.wait(timeout=2)
  except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
 finally:proc.stdin.close()
after={p:F.sha(p)for p in protected};F.dump(root/'protected-after.json',after)
r={'schema':'phase76-native-owner-install-smoke-v1','returncode':rc,'timeout':timeout,'wall_seconds':time.monotonic()-t,'source_sha256':source,'protected_unchanged':protected==after,'game_runs':0,'guest_instructions_executed':0}
if(root/'result.json').exists():r['evidence']=json.loads((root/'result.json').read_text())
F.dump(root/'summary.json',r)
F.require(rc==0 and not timeout and protected==after and 'evidence'in r,'native install smoke process failure')
e=r['evidence'];F.require(e['pass']and e['initial']==e['after_install'],'native install failed or mutated CPU')
F.require((root/'before.fullram').read_bytes()==(root/'after_install.fullram').read_bytes(),'install changed guest RAM')
F.require(e['initial']['pc']==0xbfc00000 and e['initial']['cycles']==0 and e['next_tick']['pc']==0xbfc00000 and e['next_tick']['cycles']==0,'guest instructions executed')
F.require(e['immediate_after_reset']['cycles']==0 and e['reset_summary']['rejection']=='reset_forbidden'and e['reset_is_stopped'],'Reset did not stop immediately')
F.dump(root/'verified.json',{'passed':True,'schema':r['schema'],'source_sha256':source,'hooks':e['hooks'],'listeners':e['listeners'],'check_alive':e['check_alive'],'all_handles_enabled':e['all_hooks_enabled']and e['hooks_enabled_after_gc'],'reset_rejection':e['reset_summary']['rejection'],'protected_unchanged':True,'guest_instructions_executed':0})
print((root/'verified.json').read_text())
