#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Pinned finite title clock bench. Every guest run needs --execute-once."""
import argparse, hashlib, json, os, resource, struct, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
PRIVATE=HERE.parent
APPDIR=PRIVATE/'redux-396/squashfs-root'
APP=APPDIR/'AppRun'
BIOS=APPDIR/'usr/share/pcsx-redux/resources/openbios.bin'
PINS={
 'app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec',
 'bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f',
 'A':{'bin':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7','cue':'20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090','exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'},
 'B':{'bin':'fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f','cue':'461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0','exe':'2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'}}
def need(x,m):
 if not x:raise ValueError(m)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def lua(x):
 if type(x)is bool:return str(x).lower()
 if type(x)is int:return str(x)
 if type(x)is str:return json.dumps(x)
 if type(x)is dict:return '{'+','.join('['+lua(k)+']='+lua(v) for k,v in x.items())+'}'
 raise TypeError(x)
def environment(work,driver):
 env=os.environ.copy()
 env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),TITLE_CLOCK_RUN=str(work),MALLOC_ARENA_MAX='2',LD_LIBRARY_PATH=str(APPDIR/'usr/lib'),SDL_AUDIO_DRIVER=driver,SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'))
 env.pop('SDL_AUDIODRIVER',None)
 return env
def command(work,source):
 return [str(APP),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'new-card1.mcd'),'-memcard2',str(work/'new-card2.mcd'),'-bios',str(BIOS),'-exec','dofile('+json.dumps(str(source))+')']
def preflight():
 need(sha(APP)==PINS['app'] and sha(BIOS)==PINS['bios'],'Pinned approved tool')
 index=1
 while (HERE/('preflight-%02d'%index)).exists():index+=1
 work=HERE/('preflight-%02d'%index);work.mkdir()
 src=work/'preflight.lua'
 src.write_text('''local ffi=require('ffi')
assert(tonumber(PCSX.getCPUCycles())==0)
assert(loadfile('''+lua(str(HERE/'observer.lua'))+'''))
assert(PCSX.settings.spu.Speed==1 and PCSX.settings.spu.UseNullSync==false)
assert(PCSX.settings.spu.Mute==false and PCSX.settings.spu.Streaming==true)
local b=Support.File.buffer();b:write('clock-fixture');b:rSeek(0)
local sl=b:readToSlice(13);assert(sl.size==13)
local out=Support.File.open('''+lua(str(work/'move-slice.bin'))+''','TRUNCATE')
assert(not out:failed());out:writeMoveSlice(sl);assert(out:wTell()==13);out:close();b:close()
local names={};for k,v in pairs(PCSX.SPU or {})do names[#names+1]=k end;table.sort(names)
print('SPU_PUBLIC_KEYS '..table.concat(names,','))
print('TITLE_CLOCK_PREFLIGHT_PASS cycles='..tonumber(PCSX.getCPUCycles()))
assert(tonumber(PCSX.getCPUCycles())==0);PCSX.quit(0)
''')
 cmd=command(work,src)
 with (work/'runtime.log').open('xb') as log:
  r=subprocess.run(cmd,cwd=work,env=environment(work,'dummy'),stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=30)
 text=(work/'runtime.log').read_text(errors='replace')
 ok=r.returncode==0 and 'TITLE_CLOCK_PREFLIGHT_PASS cycles=0' in text and (work/'move-slice.bin').read_bytes()==b'clock-fixture'
 report={'passed':ok,'game_execution':False,'guest_cycles':0 if ok else None,'command':cmd,'returncode':r.returncode,'observer_sha256':sha(HERE/'observer.lua'),'run_bench_sha256':sha(Path(__file__))}
 dump(work/'result.json',report);print(text);need(ok,'Preflight failed');dump(HERE/'latest-preflight.json',dict(report,result_path=str(work/'result.json')));return report
def run(label,capture,execute_once,timeout):
 need(execute_once,'Explicit --execute-once required');need(timeout==900,'Fixed watchdog')
 pre=json.loads((HERE/'latest-preflight.json').read_text());need(pre['passed'] and pre['observer_sha256']==sha(HERE/'observer.lua') and pre['run_bench_sha256']==sha(Path(__file__)),'Matching zero-cycle preflight')
 if label=='A':paths={k:PRIVATE/'inputs'/('ps1-original.'+k) for k in ['bin','cue','exe']}
 else:
  base=PRIVATE/'title-media-restore/title-nativecache-candidate';paths={'bin':base/'srw3.bin','cue':base/'srw3.cue','exe':base/'boot.exe'}
 paths.update(app=APP,bios=BIOS)
 before={k:sha(v) for k,v in paths.items()}
 need(before==dict(PINS[label],app=PINS['app'],bios=PINS['bios']),'Full approved media/tool identity')
 work=HERE/(label.lower()+('-on' if capture else '-off'));work.mkdir()
 ex=paths['exe'].read_bytes();load=struct.unpack_from('<I',ex,24)[0]
 pcs=[0x80054274,0x80069d30,0x8008881c,0x80095758,0x80055d20,0x80055dc4,0x800a5bdc]
 words={p:struct.unpack_from('<I',ex,2048+p-load)[0] for p in pcs}
 cfg={'capture':capture,'first_frame':9000,'frame_bound':18000,'code_words':words}
 (work/'config.lua').write_text('return '+lua(cfg)+'\n')
 frozen=work/'observer.lua';frozen.write_bytes((HERE/'observer.lua').read_bytes())
 sources={str(p):sha(p) for p in [Path(__file__),frozen,work/'config.lua',HERE/'observer.lua']}
 cmd=command(work,frozen)+['-iso',str(paths['cue']),'-run']
 env=environment(work,'disk')
 dump(work/'freeze.json',{'media_label':label,'capture':capture,'input_paths':{k:str(v)for k,v in paths.items()},'sha256':before,'source_sha256':sources,'command':cmd,'cpu_affinity':sorted(os.sched_getaffinity(0)),'nice':os.nice(0),'audio_env':{k:v for k,v in env.items()if k.startswith('SDL_')},'stop':'first map-loop setup plus one VSync','frame_bound':18000,'timeout_seconds':900})
 with (work/'launch-once.marker').open('x') as f:f.write('One natural cold boot; no retry or restore.\n')
 start=time.monotonic();timed=False
 def limits():resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
 with (work/'runtime.log').open('xb') as log:
  p=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
  try:rc=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   timed=True;p.terminate()
   try:rc=p.wait(timeout=3)
   except subprocess.TimeoutExpired:p.kill();rc=p.wait()
  finally:p.stdin.close()
 after={k:sha(v) for k,v in paths.items()}
 r={'media_label':label,'capture':capture,'returncode':rc,'timed_out':timed,'process_wall_seconds':time.monotonic()-start,'input_sha256':before,'after_sha256':after,'inputs_unchanged':before==after,'sources_unchanged':sources=={k:sha(k) for k in sources},'natural_cold_boot_count':1,'guest_memory_or_register_writes':0,'snapshot_restore':False,'native_pacing_acceptance':'pending clock analysis'}
 if (work/'stop.json').exists():r['stop']=json.loads((work/'stop.json').read_text())
 dump(work/'run.json',r);print(json.dumps(r,indent=2));need(r['inputs_unchanged'] and r['sources_unchanged'],'Protected identity changed');return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--preflight',action='store_true');p.add_argument('--label',choices=['A','B']);p.add_argument('--capture',action='store_true');p.add_argument('--execute-once',action='store_true');p.add_argument('--timeout',type=int,default=900);a=p.parse_args()
 if a.preflight:preflight()
 else:need(a.label,'Explicit A or B');run(a.label,a.capture,a.execute_once,a.timeout)
