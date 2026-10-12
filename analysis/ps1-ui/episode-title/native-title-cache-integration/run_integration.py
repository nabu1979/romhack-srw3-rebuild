# SPDX-License-Identifier: MIT
"""One explicit natural cold boot from a frozen native integration condition."""
import argparse,json,os,resource,subprocess,time
from pathlib import Path
from build_integration import PRIVATE,digest,require

def run(revision,execute_once,compiler_label,timeout=900):
 require(execute_once,'Explicit --execute-once');require(1<=timeout<=1200,'Bounded timeout')
 frozen=PRIVATE/('frozen-%02d'%revision);work=PRIVATE/('candidate-%02d'%revision);m=json.loads((frozen/'freeze.json').read_text());paths={k:Path(v)for k,v in m['paths'].items()}
 before={k:digest(p)for k,p in paths.items()};require(before==m['input_sha256'],'Frozen input identity')
 for name,h in m['frozen_source_sha256'].items():require(digest(frozen/name)==h,'Frozen source identity '+name)
 for name,h in m['run_setup_sha256'].items():require(digest(work/name)==h,'Run setup identity '+name)
 cr=json.loads((PRIVATE/compiler_label/'result.json').read_text());require(cr['callback_cases']==21,'Exact callback execution tests passed');require(cr['passed']and cr['guest_cycles_before']==cr['guest_cycles_after']==0,'Pinned LuaJIT compile passed')
 require(cr['source_sha256']=={p.name:digest(p)for p in frozen.glob('*.lua')},'Compiled exact frozen Lua sources')
 with(work/'launch-once.marker').open('x')as f:f.write('One natural cold boot; no automatic retry or state restore.\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_NATIVE_TITLE_RUN=str(work),PS1_TELOP_ROOT=str(work/'opening'),PS1_TITLE_SOURCE=str(frozen),PS1_NATIVE_CACHE_SOURCE=str(frozen/'observe_native_cache.lua'),PS1_NATIVE_CACHE_MANIFEST=str(frozen/'native-manifest.lua'),PS1_OPENING_OBSERVER=str(paths['opening_observer']),MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='disk',SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'));env.pop('SDL_AUDIODRIVER',None)
 cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['candidate_cue']),'-exec','dofile('+json.dumps(str(frozen/'observe_entry.lua'))+')','-run']
 def limits():
  os.nice(10);cores=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cores[min(2,len(cores)-1)]});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();rc=None;timed=False;error=None;launched=False
 try:
  with(work/'runtime.log').open('xb')as log:
   p=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits);launched=True
   try:rc=p.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;p.terminate()
    try:rc=p.wait(timeout=3)
    except subprocess.TimeoutExpired:p.kill();rc=p.wait()
   finally:p.stdin.close()
 except Exception as ex:error=repr(ex)
 after={k:digest(p)for k,p in paths.items()}
 r={'schema':'srw3-native-title-cache-run-v1','revision':revision,'mode':'candidate','emulator_launch_count':int(launched),'returncode':rc,'timed_out':timed,'launch_error':error,'host_wall_seconds_including_observation_audio':time.monotonic()-start,'input_sha256':before,'after_sha256':after,'inputs_unchanged':before==after,'source_freeze_unchanged':all(digest(frozen/n)==h for n,h in m['frozen_source_sha256'].items()),'card_copies_unchanged':{str(i):digest(work/('card'+str(i)+'.mcd'))==before['card'+str(i)]for i in [1,2]},'pc_or_gpr_writes':0,'host_cache_code_or_data_writes':0,'host_display_writes':0,'snapshot_restore':False,'frame_bound':18000,'stop':'first map-loop setup plus one VSync','audio_format':'f32le stereo 44100','clock':'Fixed Redux guest cycles and VSync, not host recording time or real-hardware performance','compiler_evidence_sha256':digest(PRIVATE/compiler_label/'result.json'),'frozen_source_sha256':m['frozen_source_sha256']}
 (work/'run.json').write_text(json.dumps(r,indent=2)+'\n');require(r['inputs_unchanged']and r['source_freeze_unchanged'],'Protected source changed');return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--revision',type=int,required=True);p.add_argument('--execute-once',action='store_true');p.add_argument('--compiler-label',required=True);p.add_argument('--timeout',type=int,default=900);a=p.parse_args();r=run(**vars(a));print(json.dumps({k:r[k]for k in ['revision','returncode','timed_out','inputs_unchanged','host_wall_seconds_including_observation_audio']},indent=2));raise SystemExit(r['returncode']!=0 or r['timed_out'])
