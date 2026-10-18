#!/usr/bin/env python3
"""Fixed existing normal-control trial. Only host events, CPU endpoints and images."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,sys,types
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OLD=ROOT/'public/owned-visual-integration-v1/run_trial.py'
OLD_SHA='5f6285a4d7d58a9b7724f6cec639b25359249fec359621785873b520f0dadc80'
TIMING=ROOT/'public/visual-skip-host-timing-v1/run_trial.py'
TIMING_SHA='7af11ab69b83d0c1ad18ef9f35727fb417bf4e2bb72c2e6cc14f829686120d53'
BINARY_SHA='098341973ed5a702039f0f35f56fe017516cb7fbdc4a388c8cbe837984258aa2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('trial anchor cardinality')
 return s.replace(a,b)
def main():
 if sha(OLD)!=OLD_SHA or sha(TIMING)!=TIMING_SHA:raise ValueError('existing harness identity')
 off='--semantic-off' in sys.argv
 if off:sys.argv.remove('--semantic-off')
 if off:os.environ.pop('PSX_SRW_SEMANTIC_SKIP',None)
 else:os.environ['PSX_SRW_SEMANTIC_SKIP']='fixture-v1'
 run=Path(sys.argv[sys.argv.index('--run')+1]);square='--square' in sys.argv
 spec=importlib.util.spec_from_file_location('semantic_host_timing',TIMING);timing=importlib.util.module_from_spec(spec);spec.loader.exec_module(timing)
 source=OLD.read_text()
 source=replace(source,"(saves/state.name).write_bytes(state.read_bytes())","(saves/state.name).write_bytes(state.read_bytes())\n make_profile(run)")
 source=replace(source,"str(ROOT/'private/project/game.toml')","str(run/'game.toml')")
 source=replace(source,"result['begin_observed_monotonic']=time.monotonic();old=","result['begin_observed_monotonic']=time.monotonic();result['host_cpu_begin']=cpu_endpoint(p);old=")
 source=replace(source,"result['resume_observed_monotonic']=time.monotonic();break","result['resume_observed_monotonic']=time.monotonic();result['host_cpu_end']=cpu_endpoint(p);break")
 trial=types.ModuleType('semantic_ordinary_trial');trial.__file__=str(OLD)
 trial.__dict__.update(cpu_endpoint=timing.cpu_endpoint,make_profile=make_profile)
 exec(compile(source,str(OLD),'exec'),trial.__dict__);trial.BINARY_SHA=BINARY_SHA
 error=None
 try:trial.main()
 except SystemExit as e:error=e
 if not (run/'result.json').exists():
  if error:raise error
  raise RuntimeError('trial result missing')
 p=run/'result.json';result=json.loads(p.read_text());text=(run/'runtime.log').read_text(errors='replace')
 events=re.findall(r'^\[srw-semantic\] ([a-z-]+)$',text,re.M)
 expected=['installed','second-resource-ready','restored','audio-cleanup','normal-terminal'] if square and not off else []
 result.update(semantic_enabled=not off,semantic_events=events,semantic_expected_events=expected,
               semantic_lifecycle_pass=events==expected,overlay_cache_enabled=False,
               copied_vm_hook_interpreted=True,new_guest_logging=False)
 if 'host_cpu_begin' in result and 'host_cpu_end' in result:
  result['host_timing']=timing.measure(result.pop('host_cpu_begin'),result.pop('host_cpu_end'))
 result['success']=result['success'] and result['semantic_lifecycle_pass']
 p.write_text(json.dumps(result,indent=2)+'\n')
 print('semantic-result',json.dumps({k:result[k] for k in ['success','semantic_events','exit_code','scope']}),flush=True)
 if 'host_timing' in result:print('host-timing',json.dumps(result['host_timing']),flush=True)
 if not result['success']:raise SystemExit(1)
def make_profile(run):
 original=ROOT/'private/project/game.toml';before=sha(original);s=original.read_text()
 s=replace(s,'overlay_cache = true','overlay_cache = false')
 # Preserve original resources when moving the existing configuration file.
 for old,new in [('exe = "disc/SLPS_025.30"','exe = "'+str(ROOT/'private/project/disc/SLPS_025.30')+'"'),
                 ('disc = "../decoded/SRW3_UI_20261013.cue"','disc = "'+str(ROOT/'private/decoded/SRW3_UI_20261013.cue')+'"'),
                 ('bios_config = "../../psxrecomp/bios/OpenBIOS.toml"','bios_config = "'+str(ROOT/'psxrecomp/bios/OpenBIOS.toml')+'"')]:s=replace(s,old,new)
 if re.search(r'^overlay_autocompile_cmd(?:_tcc)?\s*=',s,re.M):raise ValueError('unexpected overlay compiler configuration')
 (run/'game.toml').write_text(s)
 (run/'profile-identity.json').write_text(json.dumps({'original_sha256':before,'copy_sha256':sha(run/'game.toml'),'overlay_cache':False,'resource_references_relocated':True},indent=2)+'\n')
 if sha(original)!=before:raise RuntimeError('original profile changed')
if __name__=='__main__':main()
