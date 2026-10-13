#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exactly one bounded continuation from the frozen Phase67 reaction prompt."""
import argparse,hashlib,importlib.util,json,os,resource,shutil,struct,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;PRIVATE=HERE.parent;REPO=PRIVATE.parent/'repo-candidate'
spec=importlib.util.spec_from_file_location('phase67',PRIVATE/'phase67-gm-postbattle-save-load/run_slice.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
sha,lua,dump,require=base.sha,base.lua,base.dump,base.require
SOURCE=PRIVATE/'phase67-gm-postbattle-save-load/01-open-system'
SOURCE_SHA='79ee2398a1b1192a4a1eadfd92980c009f80a6c9d5da652bdd6509d9e2f42df6'

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args()
 paths=base.protected();pins={k:sha(v)for k,v in paths.items()};require(pins==base.PINS,'phase66 source/tool/media changed')
 source={'snapshot':SOURCE/'final.snapshot',**{'card'+str(n):SOURCE/f'new-card{n}.mcd'for n in (1,2)}}
 require(sha(source['snapshot'])==SOURCE_SHA,'wrong one-way continuation snapshot')
 for n in (1,2):require(sha(source['card'+str(n)])==base.PINS['card'+str(n)],'wrong continuation cards')
 nativebase=PRIVATE/'phase66-gm-native-diagnostic';resourcebase=REPO/'analysis/sfc-ps1-rules/ps1/resource-handoff/observe_resources.lua'
 build=json.loads((HERE/'observer-build.json').read_text());require(sha(HERE/'native_observer.lua')==build['output_sha256']and sha(nativebase/'native_observer.lua')==build['base_source_sha256'],'observer derivative/source changed')
 require(sha(nativebase/'glue.lua')=='998e855adfc7b70b18c799053c6b42e39029146a0740bd3def8448e14d70cbb5','glue pin mismatch')
 ram=(SOURCE/'final.ram').read_bytes();rows={}
 for n in [7,62,63]:
  raw=ram[0x19a218+16*n+2];off=0x19ac28+30*raw;robot,hp,en=struct.unpack_from('<H',ram,off)[0],*struct.unpack_from('<HH',ram,off+22)
  rows[str(n)]={'raw_index':raw,'robot_id':robot,'hp':hp,'en':en}
 manifest=json.loads((base.MEDIA/'media-manifest.json').read_text());require(manifest['function']['candidate_sha256']==base.FUNCTION_SHA,'candidate mismatch')
 pcset=set(range(0x8007B598,0x8007BC0C,4))|set(json.loads((nativebase/'native-contract.json').read_text())['required_external_pcs'])
 pcset|={r['address']for r in json.loads((PRIVATE/'resource-private-instruction-gates.json').read_text())}
 pcset|={0x80064578,0x8006468C,0x800D0CE0,0x800D0CE8}
 exe=paths['candidate_exe'].read_bytes();load=struct.unpack_from('<I',exe,24)[0];words={pc:struct.unpack_from('<I',exe,2048+pc-load)[0]for pc in pcset}
 spans=[]
 for span in json.loads((nativebase/'native-contract.json').read_text())['required_table_ranges']:
  addr,n=span['address'],span['length'];bs=exe[2048+addr-load:2048+addr-load+n];require(len(bs)==n,'invalid selected table');spans.append({'address':addr,'expected':list(bs)})
 actions=[{'frame':30,'button':'CIRCLE','down':True},{'frame':40,'button':'CIRCLE','down':False}]
 if not a.execute:print(json.dumps({'preflight':True,'execute':False,'frames':6600,'additional_exchange_cap':1,'actual_cap':2,'commit_cap':1,'actions':actions,'initial_rows':rows}));return
 work=HERE/'run-01';require(not work.exists(),'fresh one-way run required');work.mkdir()
 continuity={k:sha(v)for k,v in source.items()}
 for n in(1,2):shutil.copyfile(source['card'+str(n)],work/f'new-card{n}.mcd')
 shutil.copyfile(source['snapshot'],work/'input.snapshot')
 cfg={'natural':False,'frames':6600,'actions':actions,'snapshot':str(work/'input.snapshot'),'contract_path':str(nativebase/'resource_contract.lua'),'raw_index_width':1,'event_cap':20000,'screenshots':True,'expected_commit_count':1,'provenance':{'redux_build':'396','bios':'OpenBIOS'},'code_words':words,'capture_frames':list(range(300,6601,300))}
 native={'code_words':words,'selected_table_spans':spans,'mapping':{int(k):v for k,v in manifest['candidate_mapping'].items()},'labels':manifest['candidate_labels'],'previous_state':None,'natural':False,'frames':6600,'stage':'resource','module_path':str(HERE/'native_observer.lua'),'base_observer':str(resourcebase),'initial_resources':rows}
 (work/'config.lua').write_text('return '+lua(cfg)+'\n');(work/'native-config.lua').write_text('return '+lua(native)+'\n')
 code={str(x):sha(x)for x in [Path(__file__),HERE/'native_observer.lua',nativebase/'glue.lua',resourcebase,nativebase/'resource_contract.lua']}
 dump(work/'provenance.json',{'source':{k:{'path':str(v),'sha256':continuity[k]}for k,v in source.items()},'source_pins':pins,'observer_sources':code,'initial_rows':rows,'actions':actions,'frames':6600,'scope':{'exchange_cap':1,'actual_cap':2,'commit_cap':1,'fixed_diagnostic_reentry':False,'result_injection':False}})
 app=base.APP;env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_RESOURCE_RUN=str(work),PHASE66_RUN=str(work),MALLOC_ARENA_MAX='2',LD_LIBRARY_PATH=str(app/'usr/lib'))
 cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'new-card1.mcd'),'-memcard2',str(work/'new-card2.mcd'),'-bios',str(paths['bios']),'-iso',str(paths['candidate_cue']),'-exec','dofile('+json.dumps(str(nativebase/'glue.lua'))+')','-run']
 def limits():os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 t=time.monotonic();timed=False
 with(work/'runtime.log').open('xb')as log:
  proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
  try:rc=proc.wait(timeout=300)
  except subprocess.TimeoutExpired:
   timed=True;proc.terminate()
   try:rc=proc.wait(timeout=3)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
  finally:proc.stdin.close()
 result={'returncode':rc,'timed_out':timed,'wall_seconds':time.monotonic()-t,'protected_inputs_unchanged':pins=={k:sha(v)for k,v in paths.items()},'source_snapshot_cards_unchanged':continuity=={k:sha(v)for k,v in source.items()},'observer_sources_unchanged':code=={k:sha(k)for k in code},'cold_boot':False,'postbattle_save_executed':False}
 for name in ['observer-state.json','stop.json']:
  if(work/name).exists():result[name]=json.loads((work/name).read_text())
 dump(work/'run.json',result);print(json.dumps(result,indent=2));require(result['protected_inputs_unchanged']and result['source_snapshot_cards_unchanged']and result['observer_sources_unchanged'],'protected input changed')
if __name__=='__main__':main()
