#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import hashlib,importlib.util,json,re
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PUBLIC=ROOT/'public'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,why):
 if not ok:raise ValueError(why)
def verify():
 module_path=PUBLIC/'sfc-normal-attack-token-v7/semantic_recipe.py'
 spec=importlib.util.spec_from_file_location('semantic_recipe',module_path);recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe);recipe.verify()
 old_wrapper=(PUBLIC/'sfc-production-action-runtime-v6/runtime_bridge.cpp').read_text()
 new_wrapper=(HERE/'runtime_bridge.cpp').read_text()
 for k in ('move_record_post_mark','move_mark_context'):new_wrapper=new_wrapper.replace('case a::Error::'+k+':return "'+k.replace('_','-')+'";','')
 need(new_wrapper.replace('normal_attack_token_v7','normal_attack_token_v6').replace('sfc-normal-attack-token-v7','sfc-normal-attack-token-v6').replace('normal_menu_pending_v7','normal_menu_pending_v6')==old_wrapper,'wrapper exact reverse; only new fixed failure names')
 pins=json.loads((HERE/'input-pins.json').read_text())['files']
 for name,digest in pins.items():need(sha(ROOT/name)==digest,'source pin '+name)
 for directory in ('sfc-production-card-runtime','sfc-normal-attack-token-v7','sfc-normal-move-lease-v2'):
  manifest=PUBLIC/directory/'artifact-manifest.json'
  for name,digest in json.loads(manifest.read_text())['files'].items():need(sha(manifest.parent/name)==digest,'frozen predecessor '+name)
 old=(PUBLIC/'sfc-production-card-runtime/runtime_bridge.cpp').read_text();new=(HERE/'runtime_bridge.cpp').read_text()
 exports=['profile_test_bootstrap','rifle_restore_request','rifle_restore_buffer_begin','rifle_restore_buffer_applied','rifle_restore_commit','rifle_restore_abort','rifle_reset','rifle_admit','rifle_evasion','rifle_barrier','rifle_publish','rifle_producer_finish','rifle_commit_enter','rifle_commit_finish']
 for suffix in exports:
  pattern=r'extern "C" [^\n]+ srw_sfc_'+suffix+r'\([^\n]*\n';a=re.findall(pattern,old);b=re.findall(pattern,new);need(len(a)==len(b)==1 and a==b,'reject export '+suffix)
 def dispatch(s):return s[s.index('int card_dispatch('):s.index('\n}\n}\nextern "C" void srw_sfc_production_prepare_and_start')]
 need(dispatch(new).replace('action_dispatch(cpu,pre,memory,bridge->active());\n ','')==dispatch(old),'card core dispatch exact reverse')
 need(new.count('h::Host host;')==1 and new.count('host.start(hooks)')==1 and new.count('std::make_unique<a::Recognizer>(host.lifetime(),source)')==1,'one Host and borrowed Lifetime')
 need(new.index('action=std::make_unique')<new.index('std::atexit')<new.index('host.start(hooks)'),'fallible setup before reserve')
 need(new.index('action_dispatch(cpu,pre,memory,bridge->active())')<new.index('bridge->before(memory'),'invalidate before card mutation')
 need('action->invalidate(a::Reason::card_operation,out)' in new,'card invalidation')
 old_backend=(PUBLIC/'sfc-production-card-runtime/card_backend.cpp').read_text();backend=(HERE/'card_backend.cpp').read_text()
 need(backend[:backend.index('BackendError validate_action_backend')].rstrip()==old_backend[:old_backend.rfind('\n}')].rstrip(),'original backend unchanged')
 pure=(PUBLIC/'sfc-normal-attack-token-v7/test_action_token.cpp').read_text();fixture=(HERE/'synthetic_action_fixture.hpp').read_text()
 for text in (pure[pure.index('struct Fixture {'):pure.index('void prefix(')],pure[pure.index('const std::pair<std::uint32_t,std::uint32_t> attack_path[]'):pure.index('void attack_prefix(')],pure[pure.index('const std::pair<std::uint32_t,std::uint32_t> move_path[]'):pure.index('void prepare_move(')]):need(text.replace('CHECK(','ACTION_CHECK(') in fixture,'exact pure synthetic fixture')
 for token in ('initialize_test_once','fixture_gate','profile_rifle_neutral','srw_sfc_profile_lifetime'):need(token not in new+backend,'no prototype path')
 return {'schema':'production-action-source-v7','pins':len(pins),'unchanged_reject_exports':14,'card_dispatch_exact_reverse':True,'old_backend_exact_reverse':True,'one_host':True,'borrowed_lifetime':True,'native_ready':False,'guest_logging':False}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
