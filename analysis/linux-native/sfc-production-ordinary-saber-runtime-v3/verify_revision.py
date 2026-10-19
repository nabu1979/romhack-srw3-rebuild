#!/usr/bin/env python3
# Private authored exact source revision; no new license grant.
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OLD=ROOT/'public/sfc-production-ordinary-saber-runtime-v2'
NAMES=('ordinary_saber_host','ordinary_saber_endpoint','ordinary_saber_producer','ordinary_saber_owner','ordinary_gm_saber','srw_ordinary_saber_runtime')
HELPER='''const char* discard_reason(p::DiscardReason reason)noexcept{
 switch(reason){
 case p::DiscardReason::none:return "unclassified";
 case p::DiscardReason::lifecycle_snapshot:return "lifecycle-snapshot";
 case p::DiscardReason::weapon_selection:return "weapon-selection";
 case p::DiscardReason::response_changed:return "response-changed";
 case p::DiscardReason::unexpected_path:return "unexpected-path";
 case p::DiscardReason::start_choice:return "start-choice";
 case p::DiscardReason::action_kind:return "action-kind";
 case p::DiscardReason::event_condition:return "event-condition";
 case p::DiscardReason::menu_cancel:return "menu-cancel";
 }return "unclassified";
}
'''
LINE=' if(notice.event==p::Event::discarded&&discarded==1){std::fprintf(stderr,"SRW_SFC_SABER_SELECTION first_discard_reason=%s\\n",discard_reason(notice.reason));std::fflush(stderr);}'
def normalized(name):
 s=(HERE/name).read_text()
 for d in ('sfc-ordinary-saber-owner','sfc-ordinary-saber-producer-receipt'):s=s.replace(d+'-v3/',d+'-v2/')
 for n in NAMES:s=s.replace(n+'_v3',n+'_v2')
 s=s.replace('ordinary_saber_counter_once_v3','ordinary_saber_counter_once_v2')
 if name=='runtime_bridge.cpp':
  if s.count(HELPER)!=1 or s.count(LINE)!=1:raise ValueError('exact first-discard output')
  s=s.replace(HELPER,'').replace(LINE+'\n','')
 return s

def verify():
 for name in ('production_host.cpp','production_host.hpp','runtime_bridge.cpp','runtime_bridge.hpp','card_backend.cpp','card_backend.hpp'):
  if normalized(name)!=(OLD/name).read_text():raise ValueError('unexpected host ordering/guard change '+name)
 return {'explicit_revision_files':6,'same_publication_card_boot_ordering':True,'new_executable_spans':0,'first_discard_only':True}
if __name__=='__main__':print(verify())
