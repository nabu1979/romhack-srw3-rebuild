#!/usr/bin/env python3
# Private authored exact revision check; no new license grant.
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent;OLD=HERE.with_name('sfc-ordinary-saber-producer-receipt-v2')
REASONS=('lifecycle_snapshot','weapon_selection','response_changed','unexpected_path','start_choice','action_kind','event_condition','menu_cancel')
def normalized(name):
 s=(HERE/name).read_text().replace('ordinary_saber_producer_v3','ordinary_saber_producer_v2')
 if name.endswith('.hpp'):
  enum='enum class DiscardReason {none,lifecycle_snapshot,weapon_selection,response_changed,\n unexpected_path,start_choice,action_kind,event_condition,menu_cancel};\n'
  if s.count(enum)!=1:raise ValueError('exact fixed enum')
  s=s.replace(enum,'').replace(';DiscardReason reason=DiscardReason::none;',';')
  s=s.replace(' void discard(Notice&,DiscardReason)noexcept;\n','')
 else:
  helper='void Gate::discard(Notice&out,DiscardReason reason)noexcept{invalidate(out);out.reason=reason;}\n'
  if s.count(helper)!=1:raise ValueError('exact disposition helper')
  s=s.replace(helper,'')
  used=re.findall(r'discard\(out,DiscardReason::([a-z_]+)\)',s)
  if len(used)!=8 or set(used)!=set(REASONS)-{'weapon_selection'}:raise ValueError('fixed existing branch classification')
  s=re.sub(r'discard\(out,DiscardReason::(?:'+ '|'.join(REASONS)+r')\)', 'invalidate(out)',s)
  s=s.replace('out={Event::discarded,next.serial,DiscardReason::weapon_selection};','out={Event::discarded,next.serial};')
  s=s.replace('read(m,0x8013c048,1,value)||value>7||value==2','read(m,0x8013c048,1,value)||value!=0')
  s=s.replace('const auto expected_raw=n->pc==0x80012779?(0x5001u|(state_.menu<<1)):n->raw;\n if(raw!=expected_raw&&!wait){','if(raw!=n->raw&&!wait){')
 return s

def verify():
 for name in ('producer_receipt.hpp','producer_receipt.cpp'):
  if normalized(name)!=(OLD/name).read_text():raise ValueError('unexpected read/order/guard change '+name)
 return {'exact_revision_files':2,'new_memory_reads':0,'fixed_discard_reasons':8,'finite_kind_only_guard_change':True}
if __name__=='__main__':print(verify())
