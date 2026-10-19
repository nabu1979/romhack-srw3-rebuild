#!/usr/bin/env python3
# Private authored diagnostic-only transformation; no new license grant.
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'sfc-normal-attack-token-v5'
KINDS=('move_record_origin','move_record_destination','move_record_eligibility','move_record_planned','move_record_next','move_record_tick','move_record_cancel','move_record_cursor_refresh','move_record_viewport','move_record_control')
CLASSIFY=""" if(e==mv::Error::record){
  switch(script){
  case 0x80011a8e:return Error::move_record_origin;
  case 0x80011aa2:return Error::move_record_destination;
  case 0x80011aa5:return Error::move_record_eligibility;
  case 0x80011ad0:return Error::move_record_planned;
  case 0x80011ae6:return Error::move_record_next;
  case 0x80011afa:case 0x80011b08:return Error::move_record_tick;
  case 0x80011233:return Error::move_record_cancel;
  case 0x80011a91:case 0x80011ab8:case 0x80011ac0:return Error::move_record_cursor_refresh;
  case 0x80011aca:case 0x80011ac3:return Error::move_record_viewport;
  default:return Error::move_record_control;
  }
 }
"""
def require(ok,why):
 if not ok:raise ValueError(why)
def transform(text,name):
 text=text.replace('normal_attack_token_v5','normal_attack_token_v6')
 if name.endswith('.hpp'):
  require(text.count('move_completion }')==1,'enum');return text.replace('move_completion }','move_completion, '+', '.join(KINDS)+' }')
 old='Error movement_failure(mv::Error e) noexcept {\n';require(text.count(old)==1,'mapper')
 text=text.replace(old,'Error movement_failure(mv::Error e,std::uint32_t script) noexcept {\n'+CLASSIFY)
 require(text.count('return movement_failure(move_error);')==1,'caller');return text.replace('return movement_failure(move_error);','return movement_failure(move_error,pre.script);')
def verify():
 for name in ('action_token.cpp','action_token.hpp'):
  old=(OLD/name).read_text();new=(HERE/name).read_text();require(transform(old,name)==new,'diagnostic forward '+name)
  back=new
  if name.endswith('.hpp'):back=back.replace('move_completion, '+', '.join(KINDS)+' }','move_completion }')
  else:back=back.replace(CLASSIFY,'').replace('Error movement_failure(mv::Error e,std::uint32_t script)','Error movement_failure(mv::Error e)').replace('return movement_failure(move_error,pre.script);','return movement_failure(move_error);')
  require(back.replace('normal_attack_token_v6','normal_attack_token_v5')==old,'diagnostic exact reverse '+name)
 return {'additional_fixed_record_components':len(KINDS),'guards_and_updates_unchanged':True,'exact_reverse':True}
if __name__=='__main__':
 import json
 print(json.dumps(verify(),sort_keys=True))
