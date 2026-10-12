# SPDX-License-Identifier: MIT
"""Run one already-frozen native A/B condition once. No retries or media writes."""
import argparse,json,os,resource,subprocess,time
from pathlib import Path
from prepare_native_experiment import HERE,ROOT,PRIVATE,digest,need

def run(mode,execute_once=False,timeout=600,revision=7):
 need(execute_once,'Explicit --execute-once is required');need(mode in ['control','candidate'],'Paired mode');need(1<=timeout<=1200,'Bounded timeout')
 need(revision in (1,2,3,4,5,6,7),'Explicit supported revision')
 frozen=PRIVATE/('frozen-%02d'%revision);manifest=json.loads((frozen/'freeze.json').read_text());work=PRIVATE/('%s-%02d'%(mode,revision))
 need(manifest['schema']=='srw3-native-index-paired-freeze-v1'and manifest['revision']==revision,'Reviewed native freeze schema')
 paths={k:Path(v)for k,v in manifest['paths'].items()};before={k:digest(p)for k,p in paths.items()}
 need(before==manifest['input_sha256'],'Frozen input/source changed')
 for name,h in manifest['frozen_source_sha256'].items():need(digest(frozen/name)==h,'Frozen source changed '+name)
 for name,h in manifest['runs'][mode].items():need(digest(work/name)==h,'Run setup changed '+name)
 if mode=='candidate':
  from analyze_native_experiment import validate_run,baseline_contract,read_rows
  control=PRIVATE/('control-%02d'%revision);_,rows,_,_=validate_run(control,False)
  baseline_contract(rows,read_rows(paths['reference_events']))
  need((control/'launch-once.marker').is_file(),'Exactly one terminal control required before candidate')
 with(work/'launch-once.marker').open('x')as f:f.write('Exactly one natural cold boot. No automatic retries or resume.\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_NATIVE_TITLE_RUN=str(work),PS1_TELOP_ROOT=str(work/'opening'),PS1_TITLE_SOURCE=str(frozen),PS1_NATIVE_CACHE_SOURCE=str(frozen/'observe_native_cache.lua'),PS1_NATIVE_CACHE_MANIFEST=str(frozen/'native-manifest.lua'),PS1_OPENING_OBSERVER=str(paths['opening_observer']),MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='disk',SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'))
 env.pop('SDL_AUDIODRIVER',None)
 cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths[mode+'_cue']),'-exec','dofile('+json.dumps(str(frozen/'observe_entry.lua'))+')','-run']
 def limits():
  os.nice(10);cores=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cores[min(2,len(cores)-1)]});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();rc=None;timed=False;launched=False;error=None
 try:
  with(work/'runtime.log').open('xb')as log:
   proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits);launched=True
   try:rc=proc.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    timed=True;proc.terminate()
    try:rc=proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 except Exception as e:error=repr(e)
 finally:
  after={k:digest(p)for k,p in paths.items()}
  result={'schema':'srw3-native-index-run-v1','mode':mode,'revision':revision,'emulator_launch_count':int(launched),'returncode':rc,'timed_out':timed,'launch_error':error,
   'host_wall_seconds_including_observation_audio':time.monotonic()-start,'input_sha256':before,'after_sha256':after,'inputs_unchanged':before==after,
   'frozen_source_sha256':manifest['frozen_source_sha256'],'source_freeze_unchanged':all(digest(frozen/name)==h for name,h in manifest['frozen_source_sha256'].items()),
   'media_sha256':{k:before[mode+'_'+k]for k in ['exe','cue','disc']},'original_media_written':False,'pc_or_gpr_writes':0,'host_cache_code_or_data_writes':0,'snapshot_restore':False,
   'card_copies_unchanged':{str(i):digest(work/('card'+str(i)+'.mcd'))==before['card'+str(i)]for i in [1,2]},
   'ram_mutation':'Native media code only for candidate cache; both runs retain the same accepted six geometry byte and scoped fade display patches',
   'frame_bound':18000,'stop':'first map-loop setup plus one VSync','audio_format':'f32le stereo 44100','clock':'Redux guest cycles; no hardware performance claim',
   'monitoring_limit':'Candidate exact2048B owner CPU read/write/fetch whitelist plus DMA checks; original control region remains original heap; exactly two original MDEC constant-table reset transactions; not an all-game ownership proof'}
  (work/'run.json').write_text(json.dumps(result,indent=2)+'\n')
  need(result['inputs_unchanged']and result['source_freeze_unchanged'],'Protected sources/media changed')
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['control','candidate']);p.add_argument('--execute-once',action='store_true');p.add_argument('--timeout',type=int,default=600);p.add_argument('--revision',type=int,choices=[1,2,3,4,5,6,7],default=7);args=p.parse_args();r=run(**vars(args))
 print(json.dumps({k:r[k]for k in ['mode','returncode','timed_out','launch_error','host_wall_seconds_including_observation_audio','inputs_unchanged','card_copies_unchanged']},indent=2));raise SystemExit(r['returncode']!=0 or r['timed_out'])
