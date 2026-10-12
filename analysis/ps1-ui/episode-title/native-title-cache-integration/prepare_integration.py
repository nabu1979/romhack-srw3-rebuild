# SPDX-License-Identifier: MIT
"""Freeze one native-title/cache run and the immutable existing cache07 control."""
import argparse,copy,hashlib,importlib.util,json,os,shutil,sys
from pathlib import Path
from prepare_observers import prepare as prepare_observers
from build_integration import generated,require,digest,ROOT,HERE,PRIVATE
OLD=ROOT/'episode-title/index-cache-native/private/frozen-07'
REFERENCE=ROOT/'episode-title/index-cache-native/private/candidate-07'
def load(p,n):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def lua(v):
 if v is None:return 'nil'
 if isinstance(v,bool):return str(v).lower()
 if isinstance(v,int):return str(v)
 if isinstance(v,str):return json.dumps(v)
 if isinstance(v,list):return '{'+','.join(lua(x)for x in v)+'}'
 if isinstance(v,dict):return '{'+','.join('['+lua(k)+']='+lua(x)for k,x in v.items())+'}'
 raise TypeError(type(v))
def prepare(revision):
 require(revision>=1 and revision<=5,'Bounded explicit revision')
 frozen=PRIVATE/('frozen-%02d'%revision);run=PRIVATE/('candidate-%02d'%revision)
 require(not frozen.exists()and not run.exists(),'Fresh source freeze and run')
 require(digest(OLD/'freeze.json')=='59877eecb402272c5a69eb8ec7a6a6648fa720a1aa067f97ba6e3667304f7f98','Immutable reference07 freeze')
 old=json.loads((OLD/'freeze.json').read_text());buildp=PRIVATE/'build-01/build.json';build=json.loads(buildp.read_text());data=generated()
 require(build['schema']=='srw3-native-title-cache-integration-build-v1'and build['inputs_unchanged']and build['all_iso_records_unchanged'],'Built integration media')
 for k in ['exe','disc','cue']:require(digest(build['candidate'][k])==build['candidate']['sha256'][k],'Candidate media identity')
 for name,h in old['frozen_source_sha256'].items():require(digest(OLD/name)==h,'Unchanged old frozen source '+name)
 ar=json.loads((REFERENCE/'run.json').read_text());require(ar['returncode']==0 and ar['inputs_unchanged']and ar['source_freeze_unchanged'],'Completed referenceA')
 for k in ['app','bios','card1','card2','original_disc','original_exe','opening_observer']:
  require(digest(old['paths'][k])==ar['input_sha256'][k]==old['input_sha256'][k],'Same environment/original inputs '+k)
 paths={k:old['paths'][k]for k in ['app','bios','card1','card2','original_disc','original_exe','opening_observer']}
 paths.update(candidate_exe=build['candidate']['exe'],candidate_disc=build['candidate']['disc'],candidate_cue=build['candidate']['cue'],job=str(PRIVATE/'build-01/MAP_EFF.BIN'),build=str(buildp),reference_freeze=str(OLD/'freeze.json'),reference_run=str(REFERENCE/'run.json'),reference_events=str(REFERENCE/'events.jsonl'),reference_audio=str(REFERENCE/'game-audio.f32le'),preparer=str(Path(__file__).resolve()),observer_preparer=str(HERE/'prepare_observers.py'),runner=str(HERE/'run_integration.py'))
 before={k:digest(p)for k,p in paths.items()}
 prepare_observers(frozen,data['fade']['patch_words'])
 m=copy.deepcopy(build['observer']);m.update(helper=build['helper'],bootstrap=build['bootstrap'])
 oldmodule=load(ROOT/'episode-title/index-cache-native/public/prepare_native_experiment.py','native_title_old_prepare')
 m['bios_epc_policy']=oldmodule.bios_epc_policy(Path(paths['bios']),7)
 with Path(paths['candidate_disc']).open('rb')as f:f.seek(232455*2352+24);system=f.read(61)
 require(hashlib.sha256(system).hexdigest()==build['system_cnf_sha256'],'Same relocatedSYSTEM61B');m['system_cnf_hex']=system.hex()
 labels=data['labels'];m['title']={'copy_begin':labels['title_copy_begin'],'copy_end':labels['title_copy_end'],'copy_load':labels['title_copy_begin'],'copy_store':labels['title_copy_begin']+8}
 for name,label,returns,allowed in [('title46','shim46',[0x800d99c0,0x800d99cc],['s0','s1','s2','s3','ra','v0']),('title47','shim47',[0x800d9c30],['s0','s1','s2','s3','ra','v1'])]:
  m['functions'].append({'name':name,'entry':data['fade']['labels'][label],'returns':returns,'max_stack_bytes':0,'allowed_registers':allowed})
 (frozen/'native-manifest.lua').write_text('return '+lua(m)+'\n');shutil.copyfile(buildp,frozen/'native-build.json')
 run.mkdir();(run/'opening').mkdir()
 for p in REFERENCE.glob('expected-*.bin'):shutil.copyfile(p,run/p.name)
 shutil.copyfile(paths['job'],run/'expected-job.bin');(run/'expected-exe.payload').write_bytes(Path(paths['candidate_exe']).read_bytes()[2048:])
 for i in [1,2]:shutil.copyfile(paths['card'+str(i)],run/('card'+str(i)+'.mcd'))
 for p,q in [(REFERENCE/'config.lua',run/'config.lua'),(REFERENCE/'opening/config.lua',run/'opening/config.lua')]:shutil.copyfile(p,q)
 manifest={'schema':'srw3-native-title-cache-freeze-v1','revision':revision,'paths':paths,'input_sha256':before,'frozen_source_sha256':{p.name:digest(p)for p in frozen.iterdir()},'run_setup_sha256':{str(p.relative_to(run)):digest(p)for p in run.rglob('*')if p.is_file()},'reference':'Immutable native-cache candidate07, with original accepted host geometry/fade display','candidate':'Same native cache, scoped native fades and two native English visibility job bytes','host_display_writes':0,'host_cache_writes':0,'game_processes_before_freeze':0}
 require(before=={k:digest(p)for k,p in paths.items()},'All protected inputs unchanged while freezing')
 (frozen/'freeze.json').write_text(json.dumps(manifest,indent=2)+'\n');return {'frozen':True,'revision':revision,'source_sha256':manifest['frozen_source_sha256'],'game_processes':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--revision',type=int,required=True);a=p.parse_args();print(json.dumps(prepare(a.revision),indent=2))
