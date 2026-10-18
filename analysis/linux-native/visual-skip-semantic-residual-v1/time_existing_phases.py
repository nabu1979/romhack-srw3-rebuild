#!/usr/bin/env python3
"""Timestamp only existing fixed host lifecycle lines; binary and controls unchanged."""
from pathlib import Path
import hashlib,json,os,sys,threading,time,types
ROOT=Path(__file__).resolve().parents[2]
HARNESS=ROOT/'public/visual-skip-semantic-voice-v1/run_trial.py'
PIN='18a5dda1be0160d3a5e40721f94d160e9ce1f554d94f167d1f670e259e333f68'
MARKERS=[('scope_begin','[srw-visual-scope] begin=1 normal_end=0 cancel=0'),('installed','[srw-semantic] installed'),('second_resource_ready','[srw-semantic] second-resource-ready'),('restored','[srw-semantic] restored'),('audio_cleanup','[srw-semantic] audio-cleanup'),('scope_end','[srw-visual-scope] begin=1 normal_end=1 cancel=0'),('normal_terminal','[srw-semantic] normal-terminal')]
POLL=.005

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('host-only harness anchor')
 return s.replace(a,b)
def main():
 if sha(HARNESS)!=PIN:raise ValueError('frozen harness identity')
 if '--square' not in sys.argv or '--semantic-off' in sys.argv:raise ValueError('one fixed semantic Square only')
 run=Path(sys.argv[sys.argv.index('--run')+1]).absolute();log=run/'runtime.log'
 if run.exists():raise ValueError('fresh run required')
 stop=threading.Event();samples=[];errors=[];threads=[]
 def launch_child(*args,**kw):
  import subprocess
  child=subprocess.Popen(*args,**kw)
  def watch():
   previous=time.monotonic_ns();seen=set()
   while not stop.is_set():
    before=time.monotonic_ns()
    try:text=log.read_text(errors='replace')
    except FileNotFoundError:text=''
    after=time.monotonic_ns();lines=text.splitlines();batch=[]
    for name,line in MARKERS:
     count=lines.count(line)
     if count>1:errors.append('duplicate_fixed_lifecycle_marker');return
     if count and name not in seen:batch.append(name)
    if batch:
     # At most one CPU read per observed batch, at most seven in the scope.
     # Only CPU user/system ticks from the owned live process are retained.
     try:cpu=timing.cpu_endpoint(child)
     except (OSError,RuntimeError,ValueError):errors.append('host_cpu_endpoint_unavailable');return
     for name in batch:
      seen.add(name);samples.append({'phase':name,'event_lower_monotonic_ns':previous,'event_upper_monotonic_ns':after,'observed_cpu':cpu,'same_poll_batch':len(batch)})
     if 'normal_terminal' in seen:return
    if child.poll() is not None:
     errors.append('child_exit_before_all_markers');return
    previous=before;time.sleep(POLL)
  t=threading.Thread(target=watch,name='fixed_host_lifecycle',daemon=True);threads.append(t);t.start();return child
 source=HARNESS.read_text()
 source=replace(source,"    source=OLD.read_text()" if '    source=OLD.read_text()' in source else ' source=OLD.read_text()',
  ' source=OLD.read_text()\n source=replace(source,\'p=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT)\',\'p=launch_child(command,env=env,stdout=log,stderr=subprocess.STDOUT)\')')
 source=replace(source,'trial.__dict__.update(cpu_endpoint=timing.cpu_endpoint,make_profile=make_profile)',
 'trial.__dict__.update(cpu_endpoint=timing.cpu_endpoint,make_profile=make_profile,launch_child=launch_child)')
 module=types.ModuleType('_frozen_voice_harness');module.__file__=str(HARNESS);module.__dict__['launch_child']=launch_child
 exec(compile(source,str(HARNESS),'exec'),module.__dict__)
 import importlib.util
 timing_path=ROOT/'public/visual-skip-host-timing-v1/run_trial.py';spec=importlib.util.spec_from_file_location('_fixed_phase_cpu',timing_path);timing=importlib.util.module_from_spec(spec);spec.loader.exec_module(timing)
 result_error=None
 try:module.main()
 except BaseException as e:result_error=e
 finally:
  stop.set()
  for t in threads:t.join(timeout=2)
 names=[s['phase'] for s in samples];expected=[n for n,_ in MARKERS]
 if names!=expected:errors.append('incomplete_or_misordered_fixed_markers')
 intervals=[]
 for a,b in zip(samples,samples[1:]):
  ac=a['observed_cpu'];bc=b['observed_cpu'];hz=ac['clock_ticks_per_second']
  if hz!=bc['clock_ticks_per_second']:errors.append('host_clock_rate_changed');continue
  intervals.append({'from':a['phase'],'to':b['phase'],'wall_seconds_lower':max(0,b['event_lower_monotonic_ns']-a['event_upper_monotonic_ns'])/1e9,'wall_seconds_upper':max(0,b['event_upper_monotonic_ns']-a['event_lower_monotonic_ns'])/1e9,'observed_cpu_seconds':(bc['process_cpu_ticks']-ac['process_cpu_ticks'])/hz,'cpu_tick_seconds':1/hz,'same_observation_batch':ac==bc})
 result={'schema':'srw-existing-host-phase-timing-v1','poll_seconds':POLL,'event_names_only':True,'new_guest_logging':False,'binary_modified':False,'controls_modified':False,'all_process_threads':True,'cpu_reads':len({s['observed_cpu']['monotonic_before_ns'] for s in samples}),'clock_and_file_poll_overhead_not_subtracted':True,'phases':samples,'intervals':intervals,'errors':errors,'complete':not errors,'harness_sha256':PIN,'observer_sha256':sha(__file__)}
 (run/'host-phase-timing.json').write_text(json.dumps(result,indent=2)+'\n')
 print('host-phases',json.dumps({'complete':result['complete'],'cpu_reads':result['cpu_reads'],'intervals':intervals,'errors':errors}),flush=True)
 if result_error:raise result_error
 if errors:raise SystemExit(1)
if __name__=='__main__':main()
