#!/usr/bin/env python3
# Private authored bounded semantic addition; no new license grant.
from pathlib import Path
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'sfc-normal-attack-token-v6'
HELPER='''bool mark_context(Memory m,const Frame&f,const View&v,std::uint32_t&root,std::uint32_t&mode)noexcept{
 if(!read(m,0x8013bd3c,4,root)||!range(m,root,0xa1))return false;
 const auto byte=root+0xa0;
 if(overlap(byte,1,v.metadata,74*16)||overlap(byte,1,f.sp-0x2000u,0x2020u))return false;
 return read(m,byte,1,mode);
}
'''
CAPTURE=''' if(f.script==0x800111f9u){
  if(!next.move_route||next.movement.view().phase!=mv::Phase::completed||
     next.movement.view().post_marked)return Error::move_mark_context;
  if(!mark_context(m,f,next,next.pending.mark_root,next.pending.mark_mode))return Error::memory;
 }
'''
MARK='''  case 0x800111f9:{
   std::uint32_t root=0,mode=0;
   if(!mark_context(m,f,next,root,mode))return Error::memory;
   if(root!=pre.mark_root||mode!=pre.mark_mode)return Error::move_mark_context;
   move_error=next.movement.post_move_mark((pre.mark_mode&8u)!=0,in);break;
  }
'''
def replacements(name):
 if name.endswith('.hpp'):
  return [('move_record_control };','move_record_control, move_record_post_mark, move_mark_context };'),
          ('menu_value=0,move_x=0,move_y=0;','menu_value=0,move_x=0,move_y=0,mark_root=0,mark_mode=0;')]
 return [('bool movement_snapshot(',HELPER+'bool movement_snapshot('),
         ('x.menu_value,x.move_x,x.move_y);','x.menu_value,x.move_x,x.move_y,x.mark_root,x.mark_mode);'),
         ('  case 0x80011233:return Error::move_record_cancel;','  case 0x80011233:return Error::move_record_cancel;\n  case 0x800111f9:return Error::move_record_post_mark;'),
         (' next.pending.menu_value=menu_value;',' next.pending.menu_value=menu_value;\n'+CAPTURE.rstrip()),
         ('  case 0x80011233:move_error=next.movement.cancel(in);break;','  case 0x80011233:move_error=next.movement.cancel(in);break;\n'+MARK.rstrip())]
def transform(text,name):
 text=text.replace('normal_attack_token_v6','normal_attack_token_v7').replace('sfc-normal-move-lease/','sfc-normal-move-lease-v2/').replace('normal_move_lease','normal_move_lease_v2')
 for old,new in replacements(name):
  if text.count(old)!=1:raise ValueError('unique semantic anchor '+name+' '+old)
  text=text.replace(old,new)
 return text
def verify():
 for name in ('action_token.cpp','action_token.hpp'):
  old=(OLD/name).read_text();new=(HERE/name).read_text()
  if transform(old,name)!=new:raise ValueError('semantic forward '+name)
  for a,b in reversed(replacements(name)):
   if new.count(b)!=1:raise ValueError('unique reverse anchor '+name)
   new=new.replace(b,a)
  new=new.replace('normal_attack_token_v7','normal_attack_token_v6').replace('sfc-normal-move-lease-v2/','sfc-normal-move-lease/').replace('normal_move_lease_v2','normal_move_lease')
  if new!=old:raise ValueError('semantic exact reverse '+name)
 return {'exact_reverse_to_v6':True,'new_post_mark_site':'0x800111f9','source_graph_and_returns_unchanged':True,'battle_authority':False}
if __name__=='__main__':
 import json
 print(json.dumps(verify(),sort_keys=True))
