#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fixed-route native diagnostic, explicit execution only after parent readback gate.
No guest mutation: fresh media/candidate snapshots, ordinary controller replay,
read-only debugger observers and stop. Never adjusts seeds or controller timing.
"""
import argparse,hashlib,importlib.util,json,os,resource,shutil,struct,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
CANDIDATE_SHA='8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1'
PINS={'exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','bin':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7','cue':'20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','ram':'80b650dc73976f26c4b113fcafabd72c03f2ed916a2227f4718c4bddbd512878'}
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def require(x,msg):
 if not x:raise ValueError(msg)
def lua(x):
 if x is None:return 'nil'
 if type(x)is bool:return str(x).lower()
 if type(x)is int:return str(x)
 if type(x)is str:return json.dumps(x,ensure_ascii=True)
 if isinstance(x,list):return '{'+','.join(lua(v)for v in x)+'}'
 if isinstance(x,dict):return '{'+','.join('['+lua(k)+']='+lua(v)for k,v in x.items())+'}'
 raise ValueError('Unsupported Lua config type')
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def import_at(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def build_config(private,repo):
 os.environ['PHASE65_PRIVATE']=str(private);os.environ['PHASE65_REPO']=str(repo)
 gen=import_at('generate_candidate',private/'phase65-gm-static-gate/generate_candidate.py');g=gen.generate()
 require(hashlib.sha256(g['payload']).hexdigest()==CANDIDATE_SHA,'Candidate mismatch')
 exe=(private/'inputs/ps1-original.exe').read_bytes();load=struct.unpack_from('<I',exe,24)[0]
 code={gen.START+i:struct.unpack_from('<I',g['payload'],i)[0]for i in range(0,len(g['payload']),4)}
 external=list(range(0x8009510C,0x80095760,4))+[0x8007C69C,0x8008D5A8,0x80093F0C,0x80094034,0x800B3E88,0x800B3E8C,0x80095284,0x800952D8,0x80095304,0x80095318,0x8009534C,0x800953C4,0x800954BC,0x80095540,0x800955D0,0x800955E0,0x80095664,0x80095758,0x8009575C,0x80095760,0x800957A8,0x80064578,0x8006468C,0x800D0CE0,0x800D0CE8]
 contract=json.loads((HERE/'native-contract.json').read_text())
 external+=contract['required_external_pcs']
 for row in json.loads((private/'resource-private-instruction-gates.json').read_text()):external.append(row['address'])
 for pc in external:code[pc]=struct.unpack_from('<I',exe,2048+pc-load)[0]
 ram=(private/'resource-natural-battle/battle24-start-one-battle/initial.ram').read_bytes()
 spans=[]
 for index,span in enumerate(contract['required_table_ranges']):
  label,address,n='source_'+str(index),span['address'],span['length']
  bs=ram[address-0x80000000:address-0x80000000+n];require(len(bs)==n,'Source span outside RAM')
  require(bs==exe[2048+address-load:2048+address-load+n],'Source table differs from EXE')
  spans.append({'label':label,'address':address,'expected':list(bs)})
 return {'code_words':code,'selected_table_spans':spans,'mapping':g['mapping'],'labels':g['labels'],'previous_state':None},g

def validate_media_manifest(manifest):
 require(manifest.get('schema')=='phase66-gm-diagnostic-media-v1' and manifest.get('complete') is True and manifest.get('media_generated') is True,'Incomplete media validation')
 require(manifest.get('protected_sources_unchanged') is True,'Media source changed')
 require(manifest['function']['candidate_sha256']==CANDIDATE_SHA and manifest['function']['bytes']==1652 and manifest['function']['changed_bytes']==1211,'Wrong media function')
 require(manifest['exe']['sha256']=='d898f9eb960dcba5192920f44ecec85c96966d0399a29d3f16cbbfd910738a34' and manifest['exe']['outside_function_unchanged'] is True,'Wrong media EXE')
 whole=manifest['whole_bin_verification']
 require(whole['output_sha256']=='7782f7ae5ca257ff119b72b2e06e736ddf7d21604fa49423487deef81b23552b' and whole['compared_sectors']==246255,'Wrong full-media validation')
 require([row['lba']for row in whole['changed_sectors']]==[230257,230258],'Unexpected media sector')
 for key in ('all_undeclared_bytes_identical','headers_subheaders_unchanged','pregap_audio_unchanged','independent_edc_ecc_passed'):require(whole.get(key) is True,'Media gate failed:'+key)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--private-root',type=Path,required=True);p.add_argument('--repo-root',type=Path,required=True);p.add_argument('--media-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--phase65-readback-commit',required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
 private=a.private_root.resolve(strict=True);repo=a.repo_root.resolve(strict=True);media=a.media_dir.resolve(strict=True)
 require(len(a.phase65_readback_commit)==40 and all(c in'0123456789abcdef'for c in a.phase65_readback_commit),'Require confirmed full phase65 readback commit')
 app=private/'redux-396/squashfs-root';paths={'exe':private/'inputs/ps1-original.exe','bin':private/'inputs/ps1-original.bin','cue':private/'inputs/ps1-original.cue','ram':private/'resource-natural-battle/battle24-start-one-battle/initial.ram','app':app/'AppRun','bios':app/'usr/share/pcsx-redux/resources/openbios.bin'}
 before={k:sha(v)for k,v in paths.items()};require(before==PINS,'Original/tool/source pin mismatch')
 native,g=build_config(private,repo)
 candidate={k:media/('phase66-gm-diagnostic.'+k)for k in ['bin','cue','exe']}
 for path in candidate.values():require(path.is_file(),'Missing separately named candidate '+str(path))
 require(sha(candidate['bin'])=='7782f7ae5ca257ff119b72b2e06e736ddf7d21604fa49423487deef81b23552b','Full verified media identity mismatch')
 validate_media_manifest(json.loads((media/'media-manifest.json').read_text()))
 exedata=candidate['exe'].read_bytes();orig=paths['exe'].read_bytes();off=2048+0x8007B598-struct.unpack_from('<I',orig,24)[0]
 require(exedata[:off]==orig[:off]and exedata[off+1652:]==orig[off+1652:]and exedata[off:off+1652]==g['payload'],'Candidate EXE diff exceeds or differs from function')
 require(candidate['cue'].read_text()==paths['cue'].read_text().replace('ps1-original.bin','phase66-gm-diagnostic.bin'),'Candidate CUE mismatch')
 plan=json.loads((private/'resource-replay-plan.json').read_text());rows=plan['phase']+plan['battle'];require(len(rows)==49 and sum(x['frames']for x in rows)==36900,'Route pin mismatch')
 if not a.execute:print(json.dumps({'prepared':True,'execution':False,'candidate_sha256':CANDIDATE_SHA,'segments':49,'frames':36900}));return
 output=a.output.resolve();require(not os.path.lexists(a.output),'Fresh output required');require(output.is_relative_to(private),'Output must be private');require(not any(output==x.resolve()or output in x.resolve().parents for x in paths.values()),'Input alias');output.mkdir()
 protected={**paths,**{'candidate_'+k:v for k,v in candidate.items()}}
 protected_before={k:sha(v)for k,v in protected.items()}
 last=None;previous=None;records=[];failed=None
 try:
  for index,row in enumerate(rows):
   stage='phase'if index<18 else'battle'if index<41 else'resource'
   work=output/row['label'];work.mkdir();natural=last is None
   cfg={'natural':natural,'frames':row['frames'],'actions':row['actions']}
   if last:
    cfg['snapshot']=str(last/'final.snapshot')
    for n in(1,2):shutil.copyfile(last/f'new-card{n}.mcd',work/f'new-card{n}.mcd')
   if stage=='resource':
    cfg.update(contract_path=str(HERE/'resource_contract.lua'),raw_index_width=1,event_cap=10000,screenshots=True,expected_commit_count=int(index==48),provenance={'redux_build':'396','bios':'OpenBIOS'},code_words={r['address']:r['word']for r in json.loads((private/'resource-private-instruction-gates.json').read_text())},capture_frames=list(range(100,row['frames']+1,100)))
   (work/'config.lua').write_text('return '+lua(cfg)+'\n')
   ncfg={**native,'natural':natural,'frames':row['frames'],'stage':stage,'previous_state':previous,'module_path':str(HERE/'native_observer.lua'),'base_observer':str(HERE/('base_resources.lua'if stage=='resource'else'base_'+stage+'.lua'))}
   (work/'native-config.lua').write_text('return '+lua(ncfg)+'\n')
   env=os.environ.copy();env.update(HOME=str(work/'home'),XDG_CONFIG_HOME=str(work/'config'),XDG_CACHE_HOME=str(work/'cache'),XDG_DATA_HOME=str(work/'data'),PS1_PHASE_RUN=str(work),PS1_RESOURCE_RUN=str(work),PHASE66_RUN=str(work),MALLOC_ARENA_MAX='2',LD_LIBRARY_PATH=str(app/'usr/lib'))
   cmd=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(work),'-memcard1',str(work/'new-card1.mcd'),'-memcard2',str(work/'new-card2.mcd'),'-bios',str(paths['bios']),'-iso',str(candidate['cue']),'-exec','dofile('+json.dumps(str(HERE/'glue.lua'))+')','-run']
   def limits():
    os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
   continuity_before={str(last/'final.snapshot'):sha(last/'final.snapshot')} if last else {}
   source_before={str(x):sha(x) for x in HERE.glob('*.lua')}
   t=time.monotonic();timed=False
   with(work/'runtime.log').open('xb')as log:
    proc=subprocess.Popen(cmd,cwd=work,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
    try:rc=proc.wait(timeout=300)
    except subprocess.TimeoutExpired:
     timed=True;proc.terminate()
     try:rc=proc.wait(timeout=3)
     except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
    finally:proc.stdin.close()
   record={'label':row['label'],'stage':stage,'frames':row['frames'],'returncode':rc,'timed_out':timed,'wall_seconds':time.monotonic()-t,'candidate_snapshot_only':bool(last),'phase65_readback_commit':a.phase65_readback_commit}
   record['source_unchanged']=source_before=={x:sha(x) for x in source_before}
   record['previous_snapshot_unchanged']=continuity_before=={x:sha(x) for x in continuity_before}
   if(work/'observer-state.json').exists():previous=json.loads((work/'observer-state.json').read_text());record['native_state']=previous
   expected=row.get('expected_final_pixel_sha256')or next(x['pixels_sha256']for x in row['expected_captures']if x['label']=='final')
   if(work/'final.pixels').exists():record.update(pixel_sha256=sha(work/'final.pixels'));record['pixel_matches_original']=record['pixel_sha256']==expected
   records.append(record);dump(work/'run.json',record);dump(output/'progress.json',records);print(json.dumps(record),flush=True)
   if not record['source_unchanged'] or not record['previous_snapshot_unchanged']:failed='observer_or_snapshot_changed';break
   if rc!=0 or timed or(work/'stop.json').exists():failed='observer_stop_or_process_failure';break
   if not(work/'final.snapshot').exists()or not(work/'observer-state.json').exists():failed='missing_candidate_continuity';break
   if index<41 and not record.get('pixel_matches_original'):failed='prebattle_visual_route_mismatch';break
   last=work
 finally:
  after={k:sha(v)for k,v in protected.items()};unchanged=after==protected_before
  if not unchanged:failed='protected_input_changed'
  dump(output/'result.json',{'completed_slices':len(records),'planned_slices':49,'passed_process_route':failed is None and len(records)==49,'failure':failed,'inputs_unchanged':unchanged,'input_sha256':protected_before,'candidate_function_sha256':CANDIDATE_SHA,'phase65_readback_commit':a.phase65_readback_commit,'no_seed_or_input_adjustment':True,'native_state':previous,'acceptance_pending_semantic_review':failed is None,'records':records})
 require(failed is None,'Diagnostic not accepted: '+str(failed))
if __name__=='__main__':main()
