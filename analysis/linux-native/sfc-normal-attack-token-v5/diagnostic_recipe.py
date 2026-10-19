#!/usr/bin/env python3
# Private authored diagnostic-only transformation; no new license grant.
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'sfc-normal-attack-token-v4'
KINDS=('move_begin','move_return','move_destination','move_sequence','move_identity','move_geometry','move_record','move_occupancy','move_path','move_result','move_energy','move_logical','move_kind','move_completion')
HELPER="""Error movement_failure(mv::Error e) noexcept {
 switch(e){case mv::Error::sequence:return Error::move_sequence;case mv::Error::identity:return Error::move_identity;case mv::Error::geometry:return Error::move_geometry;case mv::Error::record:return Error::move_record;case mv::Error::occupancy:return Error::move_occupancy;case mv::Error::path:return Error::move_path;case mv::Error::energy:return Error::move_energy;case mv::Error::result:case mv::Error::none:return Error::move_result;}return Error::move_result;
}
"""
CHANGES=(
 ('if(next.movement.begin(in)!=mv::Error::none)return Error::result;','if(next.movement.begin(in)!=mv::Error::none)return Error::move_begin;'),
 ('if(!mc)return Error::result;','if(!mc)return Error::move_return;'),
 ('if(in.dest_x!=pre.move_x||in.dest_y!=pre.move_y)return Error::result;','if(in.dest_x!=pre.move_x||in.dest_y!=pre.move_y)return Error::move_destination;'),
 ('if(move_error!=mv::Error::none)return Error::result;','if(move_error!=mv::Error::none)return movement_failure(move_error);'),
 ('if(m.bytes[pre.script-0x80000000u]==0x12&&raw!=(0x5000u+2u*f.logical))return Error::result;','if(m.bytes[pre.script-0x80000000u]==0x12&&raw!=(0x5000u+2u*f.logical))return Error::move_logical;'),
 ('if(pre.script==0x80011841u&&f.logical!=pre.menu_value+1)return Error::result;','if(pre.script==0x80011841u&&f.logical!=pre.menu_value+1)return Error::move_logical;'),
 ('if(!read(m,0x8013c048,1,kind)||kind>7||raw!=(0x5001u|kind*2u))return Error::result;','if(!read(m,0x8013c048,1,kind)||kind>7||raw!=(0x5001u|kind*2u))return Error::move_kind;'),
 ('if(!next.movement.view().movement_completed)return Error::result;','if(!next.movement.view().movement_completed)return Error::move_completion;'),
)
def require(ok,why):
 if not ok:raise ValueError(why)
def transform(text,name):
 text=text.replace('normal_attack_token_v4','normal_attack_token_v5')
 if name=='action_token.hpp':
  require(text.count('result, exhausted }')==1,'enum marker');return text.replace('result, exhausted }','result, exhausted, '+', '.join(KINDS)+' }')
 require(text.count('Error Recognizer::before(')==1,'helper marker');text=text.replace('Error Recognizer::before(',HELPER+'Error Recognizer::before(')
 for old,new in CHANGES:require(text.count(old)==1,'unique diagnostic site');text=text.replace(old,new)
 return text

def verify():
 for name in ('action_token.cpp','action_token.hpp'):
  old=(OLD/name).read_text();new=(HERE/name).read_text();require(transform(old,name)==new,'exact diagnostic-only source recipe '+name)
  back=new
  if name.endswith('.cpp'):
   require(back.count(HELPER)==1,'one diagnostic mapper');back=back.replace(HELPER,'')
   for prior,changed in CHANGES:require(back.count(changed)==1,'unique reverse site');back=back.replace(changed,prior)
  else:back=back.replace('result, exhausted, '+', '.join(KINDS)+' }','result, exhausted }')
  require(back.replace('normal_attack_token_v5','normal_attack_token_v4')==old,'exact reverse '+name)
 return {'diagnostic_classes':len(KINDS),'guard_and_state_updates_unchanged':True,'exact_reverse':True}
if __name__=='__main__':
 import json
 print(json.dumps(verify(),sort_keys=True))
