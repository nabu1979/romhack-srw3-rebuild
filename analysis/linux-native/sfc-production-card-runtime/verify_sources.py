#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Read-only card seam, predecessor and native dependency verification."""
from pathlib import Path
import hashlib,importlib.util,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PUBLIC=ROOT/'public'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(ok,why):
 if not ok:raise ValueError(why)
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);exec(compile(path.read_bytes(),str(path),'exec'),m.__dict__);return m

def verify():
 pins=json.loads((HERE/'source-pins.json').read_text())['files']
 for name,digest in pins.items():require(sha(ROOT/name)==digest,'source identity: '+name)
 for directory in ('sfc-production-title-probe','sfc-production-host','sfc-profile-session-production','sfc-profile-boot-posix'):
  for name,digest in json.loads((PUBLIC/directory/'artifact-manifest.json').read_text())['files'].items():require(sha(PUBLIC/directory/name)==digest,'frozen predecessor: '+directory+'/'+name)
 old=(PUBLIC/'sfc-profile-card-neutral/card_native_bridge.cpp').read_text();backend=(HERE/'card_backend.cpp').read_text();bridge=(HERE/'runtime_bridge.cpp').read_text();title=(PUBLIC/'sfc-production-title-probe/runtime_bridge.cpp').read_text()
 ranges=lambda s:re.search(r'constexpr unsigned ranges\[\]=\{([^}]+)\};',s).group(1)
 require(ranges(old)==ranges(backend),'exact old card native range set')
 # These exported no-admission/reset bodies are unchanged from the independently
 # frozen title target. No prototype endpoint can be substituted by name.
 exports=['profile_test_bootstrap','rifle_restore_request','rifle_restore_buffer_begin','rifle_restore_buffer_applied','rifle_restore_commit','rifle_restore_abort','rifle_reset','rifle_admit','rifle_evasion','rifle_barrier','rifle_publish','rifle_producer_finish','rifle_commit_enter','rifle_commit_finish']
 for suffix in exports:
  pattern=r'extern "C" [^\n]+ srw_sfc_'+suffix+r'\([^\n]*\n'
  a=re.findall(pattern,title);b=re.findall(pattern,bridge);require(len(a)==len(b)==1 and a==b,'reject export delta: '+suffix)
 require(bridge.count('h::Host host;')==1 and bridge.count('host.start(hooks)')==1,'sole Host/bootstrap')
 for forbidden in ('new c::Bridge','make_unique','profile_session::','profile_rifle_neutral','profile_saber_neutral','initialize_test_once','fixture_gate','srw_sfc_profile_lifetime','srw_sfc_profile_invalidate_progress'):
  require(forbidden not in bridge+backend,'prototype/lazy owner dependency: '+forbidden)
 require('host.acknowledge_empty_caches(state.operation)' in bridge and 'state.save==c::Save::written' in bridge,'write/apply bound empty-cache acknowledgement')
 card=module(PUBLIC/'sfc-card-owner-bridge/prepare_card_seams.py','verify_card_seam')
 base=ROOT/'private/sfc-profile-neutral-native-o2-v1/SLPS_025.30_full_122.c';raw=base.read_bytes();text=raw.decode()
 require(text.count(card.DECL)==1 and text.count(card.PRE)==2 and text.count(card.POST)==2,'full four original callbacks')
 unpatched=text.replace(card.DECL,'',1).replace(card.PRE,'').replace(card.POST,'').encode();restored,report=card.transform(unpatched);require(restored==raw,'card seam exact reverse')
 sources=['sfc-production-host/production_host.cpp','sfc-production-host/card_owner_bridge.cpp','sfc-profile-boot-posix/boot_runtime.cpp','sfc-profile-session-production/profile_session.cpp','sfc-card-rng-lifecycle/card_rng_lifecycle.cpp','sfc-seed-contract/reset_seed.cpp','sfc-resolution-kernel/sfc_resolution_kernel.cpp','sfc-production-card-runtime/runtime_bridge.cpp','sfc-production-card-runtime/card_backend.cpp']
 closure={}
 for source in sources:
  path=PUBLIC/source;raw=subprocess.check_output(['c++','-std=c++17','-I'+str(ROOT/'psxrecomp/runtime/include'),'-MM',str(path)],text=True)
  for token in raw.replace('\\\n',' ').split(':',1)[1].split():
   p=Path(token).resolve();require(not any(x in p.parts for x in ('sfc-profile-session-v2','sfc-profile-neutral-runtime','sfc-profile-card-neutral','sfc-profile-rifle-neutral','sfc-profile-saber-neutral','sfc-profile-rifle-adapter','sfc-gundam-rifle-runtime','sfc-gm-saber-trial')),'prototype header in fresh card closure');closure[str(p.relative_to(ROOT))]=sha(p)
 return {'schema':'production-card-runtime-source-validation-v1','source_pins':len(pins),'unchanged_reject_exports':len(exports),'card_seam_exact_reverse':True,'before_callbacks':2,'after_callbacks':2,'native_ranges':8,'fresh_host_sources':sources,'header_closure':closure,'native_game_execution':False,'native_ready':False,'ordinary_play_coverage':False}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
