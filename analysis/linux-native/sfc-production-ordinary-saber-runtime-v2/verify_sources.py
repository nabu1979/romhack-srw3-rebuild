#!/usr/bin/env python3
# Private authored verification; no new license grant.
from pathlib import Path
import hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PUBLIC=ROOT/'public'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def module(p,name):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
def verify():
 for name,digest in json.loads((HERE/'input-pins.json').read_text())['files'].items():require(sha(ROOT/name)==digest,'source pin '+name)
 for directory in ('sfc-ordinary-saber-owner-v2','sfc-ordinary-saber-producer-receipt-v2','sfc-production-host','sfc-profile-session-production','sfc-profile-boot-posix'):
  path=PUBLIC/directory/('manifest.json' if directory=='sfc-ordinary-saber-producer-receipt-v2' else 'artifact-manifest.json')
  for name,entry in json.loads(path.read_text())['files'].items():
   digest=entry['sha256'] if isinstance(entry,dict) else entry
   require(sha(path.parent/name)==digest,'frozen component '+directory+'/'+name)
 for directory in ('sfc-ordinary-saber-owner-v2','sfc-ordinary-saber-producer-receipt-v2'):
  for name,digest in json.loads((PUBLIC/directory/'source-pins.json').read_text())['files'].items():require(sha(ROOT/name)==digest,'transitive pinned dependency '+name)
 module(HERE/'verify_revision.py','explicit_revision').verify()
 evidence=module(PUBLIC/'sfc-profile-neutral-runtime/verify_source_recipes.py','neutral_recipe').verify()
 require(evidence['shared_battle_hooks']==11 and evidence['card_seam']['exact_reverse'],'actual shared hook positions')
 bridge=(HERE/'runtime_bridge.cpp').read_text();host=(HERE/'production_host.cpp').read_text()
 require(bridge.count('h::Host host;')==1 and bridge.count('host.start(hooks)')==1,'sole boot owner')
 require('initialize_test_once' not in bridge+host and 'normal_attack_token' not in bridge+host,'old fixture/player path')
 require(bridge.count('expected_ring=host.lifetime().rng()')==2,'boot and P0 only ring expectation changes')
 require('psx_store_cycle_barrier();battle_backend' in bridge and 'publication-reprepare' in bridge,'barrier and reprepare')
 require('ordinary_saber_counter_once_v2' in host,'explicit bounded mode')
 return {'schema':'ordinary-saber-native-source-v2','native_ready':False,'shared_battle_hooks':11,'same_generated_source_positions':True,'card_seams_exact_reverse':True,'game_execution':False}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
