# SPDX-License-Identifier: MIT
"""Run one frozen control/candidate exactly once, with a terminal audit manifest."""
import argparse,json,os,resource,subprocess,time
from pathlib import Path
from prepare_experiment import HERE,ROOT,PRIVATE,digest
from cache_contract import need

def run(mode,execute_once=False,timeout=540,revision=3):
 need(revision==3,'Reviewed revision3 only; failed revision1 is immutable')
 need(execute_once,'Explicit --execute-once');need(mode in ['control','candidate'],'Paired mode');need(1<=timeout<=600,'Bounded timeout')
 frozen=PRIVATE/('frozen-%02d'%revision);manifest=json.loads((frozen/'freeze.json').read_text());work=PRIVATE/(mode+'-%02d'%revision)
 paths={k:Path(v)for k,v in manifest['paths'].items()};before={k:digest(p)for k,p in paths.items()}
 need(before==manifest['input_sha256'],'Frozen inputs changed')
 for name,h in manifest['frozen_source_sha256'].items():need(digest(frozen/name)==h,'Frozen source changed')
 for name,h in manifest['runs'][mode].items():need(digest(work/name)==h,'Run setup changed')
 if mode=='candidate':
  control=json.loads((PRIVATE/('control-%02d/run.json'%revision)).read_text())
  need(control['returncode']==0 and not control['timed_out'] and control['inputs_unchanged'],'Control terminal success required')
  rows=[json.loads(x)for x in (PRIVATE/('control-%02d/events.jsonl'%revision)).read_text().splitlines()]
  summaries=[r for r in rows if r['kind']=='cache_summary']
  need(len(summaries)==1 and summaries[0]['window_ended'] and summaries[0]['filled']==1 and summaries[0]['arena_intact_before_cleanup'] and summaries[0]['arena_guest_writes']==0 and summaries[0]['mdec_table_uploads']==summaries[0]['mdec_table_completions']==2*summaries[0]['mdec_epochs'] and summaries[0]['mdec_epoch_uploads']==summaries[0]['mdec_epoch_completions']==2 and not summaries[0]['mdec_pending_at_cleanup'] and not summaries[0]['mdec_armed_at_cleanup'],'Control owner and fill must pass')
  need(not any(r['kind']=='observer_error'for r in rows),'Control observer failure')
 with(work/'launch-once.marker').open('x')as f:f.write('Exactly one natural cold boot; no automatic retries.\n')
 env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_NATIVE_TITLE_RUN=str(work),PS1_TELOP_ROOT=str(work/'opening'),PS1_TITLE_SOURCE=str(frozen),PS1_CACHE_SOURCE=str(frozen/'observe_cache.lua'),PS1_OPENING_OBSERVER=str(paths['opening_observer']),MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='disk',SDL_AUDIO_DEVICE_SAMPLE_FRAMES='441',SDL_AUDIO_DISK_TIMESCALE='1',SDL_AUDIO_DISK_OUTPUT_FILE=str(work/'game-audio.f32le'))
 env.pop('SDL_AUDIODRIVER',None)
 cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'card1.mcd'),'-memcard2',str(work/'card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['cue']),'-exec','dofile('+json.dumps(str(frozen/'observe_entry.lua'))+')','-run']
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
  r={'schema':'srw3-cache-run-v1','mode':mode,'revision':revision,'emulator_launch_count':1,'returncode':rc,'timed_out':timed,
   'host_wall_seconds_including_observation_audio':time.monotonic()-start,'input_sha256':before,'after_sha256':after,'inputs_unchanged':before==after,
   'frozen_source_sha256':manifest['frozen_source_sha256'],'source_freeze_unchanged':all(digest(frozen/name)==h for name,h in manifest['frozen_source_sha256'].items()),
   'original_media_written':False,'pc_or_gpr_writes':0,'snapshot_restore':False,'card_copies_unchanged':{str(i):digest(work/('card'+str(i)+'.mcd'))==before['card'+str(i)]for i in [1,2]},
   'ram_mutation':'Scoped original-instruction heap reservation; private arena; candidate single-table-load leases; same accepted sprite/fade patches in both modes',
   'frame_bound':18000,'stop':'first map-loop setup plus one VSync','audio_format':'f32le stereo 44100','clock':'Redux guest cycles; no hardware performance claim',
   'monitoring_limit':'Fail-closed interpreter, known DMA modes with pre-range/linked-list checks, admits exact two constant MDEC tables per completed original display-reset transaction, excludes dynamic MDEC and unsafe host routes; not an all-game ownership proof'}
  (work/'run.json').write_text(json.dumps(r,indent=2)+'\n')
  need(r['inputs_unchanged']and r['source_freeze_unchanged'],'Protected inputs changed')
 print(json.dumps({k:r[k]for k in ['mode','returncode','timed_out','host_wall_seconds_including_observation_audio','inputs_unchanged','card_copies_unchanged']},indent=2))
 return r

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['control','candidate']);p.add_argument('--execute-once',action='store_true');p.add_argument('--timeout',type=int,default=540);a=p.parse_args();r=run(**vars(a));raise SystemExit(r['returncode']!=0 or r['timed_out'])
