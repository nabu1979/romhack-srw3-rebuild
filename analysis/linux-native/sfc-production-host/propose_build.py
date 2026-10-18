#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Read-only native build proposal. Never emits game source, builds, or runs."""
from pathlib import Path
import hashlib,json,importlib.util,sys,subprocess
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASE=ROOT/'private/sfc-profile-neutral-native-o2-v1'
SOURCES=['sfc-production-host/production_host.cpp','sfc-production-host/card_owner_bridge.cpp','sfc-profile-boot-posix/boot_runtime.cpp','sfc-profile-session-production/profile_session.cpp','sfc-card-rng-lifecycle/card_rng_lifecycle.cpp','sfc-seed-contract/reset_seed.cpp','sfc-resolution-kernel/sfc_resolution_kernel.cpp']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,message):
 if not ok:raise ValueError(message)
def transform_main(original):
 changes=[
 (b'extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;\n',b'extern "C" void srw_sfc_production_prepare_and_start(void) noexcept;\nextern "C" void srw_sfc_production_before_guest_reset(void) noexcept;\n'),
 (b'    std::string disc_path_str = session_disc_path(resolved_disc);\n\nsession_reboot:\n',b'    std::string disc_path_str = session_disc_path(resolved_disc);\n    srw_sfc_production_prepare_and_start();\n\nsession_reboot:\n    srw_sfc_production_before_guest_reset();\n'),
 (b'    srw_sfc_rifle_reset();\n    srw_sfc_profile_test_bootstrap();\n    psx_cycles_reset_for_boot();\n',b'    psx_cycles_reset_for_boot();\n')]
 next=original
 for old,new in changes:require(next.count(old)==1,'unique main source anchor');next=next.replace(old,new,1)
 reverse=next
 for old,new in reversed(changes):require(reverse.count(new)==1,'unique reverse source anchor');reverse=reverse.replace(new,old,1)
 require(reverse==original,'main exact reverse');require(b'srw_sfc_profile_test_bootstrap' not in next,'fixture bootstrap remains')
 require(next.count(b'srw_sfc_rifle_reset();')==1,'restore-reset rejection seam retained')
 return next

def verify():
 spec=importlib.util.spec_from_file_location('migration',HERE/'verify_migration.py');module=importlib.util.module_from_spec(spec);exec(compile((HERE/'verify_migration.py').read_bytes(),str(HERE/'verify_migration.py'),'exec'),module.__dict__);migration=module.verify()
 bv=json.loads((BASE/'build-validation.json').read_text());require(bv['schema']=='neutral-profile-native-build-validation-v1' and bv['binary_sha256']=='786b936dd2c80732a210d513894d8f027ce116fcc43a5699c4e76af64e04b259' and sha(BASE/'SRW3_UI_Native_Prototype')==bv['binary_sha256'],'neutral base binary')
 plan=json.loads((BASE/'build-plan.json').read_text());rows=json.loads((BASE/'object-map.json').read_text());require(len(rows)==480,'base link set')
 for row in rows:require(sha(Path(row['source']))==plan['source_hashes'][row['source']] and sha(Path(row['object']))==row['object_sha256'],'base source/object preservation')
 for key in ('protected','headers'):
  for path,digest in plan.get(key,{}).items():require(sha(Path(path))==digest,'base dependency identity')
 old=[r for r in rows if ROOT/'public' in Path(r['source']).parents and 'visual-skip-scope' not in Path(r['source']).parts]
 require(len(old)==31,'exact old host set')
 require({str((ROOT/'public'/s).resolve()) for s in (ROOT/'public/sfc-profile-neutral-runtime/sources.list').read_text().splitlines() if s.strip()}=={r['source'] for r in old},'old 31-TU frozen list')
 # Distinct type namespace requires all adapters/core rebuilt, never old objects.
 closure={}
 for source in SOURCES:
  path=ROOT/'public'/source
  raw=subprocess.check_output(['c++','-std=c++17','-MM',str(path)],text=True)
  for name in raw.replace('\\\n',' ').split(':',1)[1].split():
   p=Path(name).resolve();require(p.is_file(),'source dependency');require(not any(part in p.parts for part in ('sfc-profile-session-v2','sfc-profile-neutral-runtime','sfc-profile-card-neutral','sfc-profile-rifle-neutral','sfc-profile-saber-neutral','sfc-profile-rifle-adapter','sfc-profile-session','sfc-card-owner-bridge')),'prototype header in proposed production closure');closure[str(p.relative_to(ROOT))]=sha(p)
 main=transform_main((BASE/'main.cpp').read_bytes())
 return {'schema':'production-host-build-proposal-v1','native_ready':False,'game_build_permitted':False,'game_execution':False,'generated_source_written':False,'migration':migration,'old_host_tus_remove':len(old),'old_host_sources':[str(Path(r['source']).relative_to(ROOT)) for r in old],'fresh_existing_host_sources':SOURCES,'fresh_host_header_closure':closure,'main_exact_reverse':True,'proposed_main_sha256':hashlib.sha256(main).hexdigest(),'unchanged_base_objects_verified':len(rows),'native_glue_missing':['production bootstrap + every-entry C ABI wrappers','mandatory all-battle rejection exports at original ownership seams','common backend guards independent of fixture endpoints','production card native before/after wrapper + same-thread callback exclusion','snapshot/rewind blocked from boot and original restore/reset exports reject','complete source coverage of normal-play battle-start dispatch, including paths outside current fixed-profile hooks'],'limitations':['all battle entries must fail stop; never return an unowned/fallback decision','current Host route table alone is not native enforcement','ordinary card native runtime not connected to this production namespace']}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
