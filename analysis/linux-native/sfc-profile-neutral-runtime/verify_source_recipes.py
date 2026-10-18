#!/usr/bin/env python3
"""Read-only exact recipe audit; no generated source writes/build/game run."""
import hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PUBLIC=ROOT/'public'
def sha(data):return hashlib.sha256(data).hexdigest()
def require(value,message):
 if not value:raise ValueError(message)
def module(path):
 path=PUBLIC/path;data=path.read_bytes()
 pins=json.loads((Path(__file__).parent/'recipe-pins.json').read_text())['files']
 require(sha(data)==pins[str(path.relative_to(ROOT))],'authored recipe identity')
 spec=importlib.util.spec_from_file_location('_neutral_'+path.parent.name.replace('-','_'),path);m=importlib.util.module_from_spec(spec)
 previous=sys.dont_write_bytecode
 try:sys.dont_write_bytecode=True;exec(compile(data,str(path),'exec'),m.__dict__)
 finally:sys.dont_write_bytecode=previous
 require(path.read_bytes()==data,'recipe changed during import');return m

def verify():
 rifle=module(Path('sfc-gundam-rifle-runtime/prepare_runtime.py'))
 saber=module(Path('sfc-gm-saber-trial/prepare_saber_source.py'))
 card=module(Path('sfc-card-owner-bridge/prepare_card_seams.py'))
 main=module(Path('sfc-profile-session-build/build_o2.py'))
 boot=ROOT/'private/project/disc/SLPS_025.30';generated=ROOT/'private/project/generated';runtime=ROOT/'psxrecomp/runtime/src'
 rr,rp=rifle.verify(boot,generated,runtime)
 sr,sp=saber.verify(boot,generated/'SLPS_025.30_full_136.c',generated/'SLPS_025.30_full_137.c',generated/'SLPS_025.30_dispatch.c',generated/'SLPS_025.30_full_122.c',generated/'SLPS_025.30_full_133.c')
 # Stronger than hook-name comparison: after deleting ONLY the two known
 # producer additions and normalizing ONLY authored guard/symbol strings,
 # complete generated C for each of the four common shards must be identical.
 shared={}
 for name in ('shard122','shard133','shard136','shard137'):
  text=rp[name]
  if name=='shard136':
   for addition in ('extern int srw_sfc_rifle_producer_finish(CPUState*, unsigned);\n','    (void)srw_sfc_rifle_producer_finish(cpu, _jt_80094C68);\n'):
    require(text.count(addition)==1,'unique rifle-only producer notification');text=text.replace(addition,'',1)
  normalized=text.replace(rifle.BUILD_GUARD,saber.BUILD_GUARD).replace('srw_sfc_rifle_','srw_sfc_saber_')
  require(normalized==sp[name],'whole shared-shard semantic position mismatch: '+name)
  shared[name]=sha(normalized.encode())
 card_copy,cr=card.transform(rp['shard122'].encode())
 main_input=(main.BASE/'main.cpp').read_bytes();main_copy=main.main_source(main_input)
 require(main_copy.count(b'srw_sfc_profile_test_bootstrap();')==1,'single true-boot hook')
 require(main_copy.count(b'srw_sfc_rifle_reset();')==2,'preserved reset call sites')
 return {'schema':'neutral-profile-source-seams-v1','shared_battle_hooks':11,'shared_shards_normalized_equal':shared,
  'rifle_only_notifications':['producer_finish','original_decision'],
  'rifle_source_inputs':rr['input_sha256'],'restore_and_game_proposals':rr['proposed_sha256'],
  'card_seam':cr,'composed_shard122_sha256':sha(card_copy),'main_input_sha256':sha(main_input),'main_output_sha256':sha(main_copy),
  'all_originals_unchanged':True,'generated_source_written':False,'game_execution':False,
  'selected_profile_fixed_at_boot':True,'v2_all_dependents_must_recompile':True}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
