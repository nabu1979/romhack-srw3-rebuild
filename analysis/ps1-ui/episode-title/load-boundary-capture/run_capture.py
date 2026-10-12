#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Launch exactly once from a verified preparation. Explicit flag required."""
import argparse,json,os,resource,subprocess,time
from pathlib import Path
from capture_contract import HERE,PRIVATE,digest,need

def run(label,execute_once=False,timeout=540):
 need(execute_once,'Explicit --execute-once required');need(1<=timeout<=600,'Timeout bound')
 need(label and all(c.isalnum()or c in '-_'for c in label),'Label');work=PRIVATE/label
 need(work.resolve()==work and work.is_dir(),'Prepared private directory')
 m=json.loads((work/'prepared.json').read_text());paths={k:Path(v)for k,v in m['paths'].items()}
 before={k:digest(p)for k,p in paths.items()};need(before==m['input_sha256'],'Prepared input changed')
 need(digest(work/'config.lua')==m['config_sha256']and digest(work/'expected-exe.payload')==m['expected_sha256'],'Prepared expected/config changed')
 for i in [1,2]:need(digest(work/('card'+str(i)+'.mcd'))==before['card'+str(i)],'Private card copy mismatch')
 with(work/'launch-once.marker').open('x')as f:f.write('One bounded observer launch; no retry in this directory.\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_LOAD_RUN=str(work),MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='disk',SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'))
 env.pop('SDL_AUDIODRIVER',None)
 cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['cue']),'-exec','dofile('+json.dumps(str(paths['observer']))+')','-run']
 def limits():
  os.nice(10);cores=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cores[min(2,len(cores)-1)]});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();rc=None;timed=False
 try:
  with(work/'runtime.log').open('xb')as f:
   proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,preexec_fn=limits)
   try:rc=proc.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;proc.terminate()
    try:rc=proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 finally:
  after={k:digest(p)for k,p in paths.items()}
  r={'emulator_launch_count':1,'returncode':rc,'timed_out':timed,'host_wall_seconds_including_boot_observer_audio':time.monotonic()-start,'input_sha256':before,'after_sha256':after,'inputs_unchanged':before==after,'ram_writes':0,'register_writes':0,'snapshot_restore':False,'original_cards_changed':False,'copy_cards_unchanged':{str(i):digest(work/('card'+str(i)+'.mcd'))==before['card'+str(i)]for i in [1,2]},'stop':'Before title/background transition, VM fetch80010c77; fallback bounds stop before battle','frame_bound':18000,'audio_rate':44100,'audio_format':'f32le stereo','audio_timing_used_for_call_durations':False,'clock':'PCSX.getCPUCycles monotonic-checked guest cycles plus VSync counts; no hardware seconds conversion'}
  (work/'run.json').write_text(json.dumps(r,indent=2)+'\n');need(r['inputs_unchanged'],'Protected input changed')
 print(json.dumps(r,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('label');p.add_argument('--execute-once',action='store_true');p.add_argument('--timeout',type=int,default=540);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
