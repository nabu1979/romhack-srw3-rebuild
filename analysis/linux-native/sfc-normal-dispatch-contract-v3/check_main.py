#!/usr/bin/env python3
# Private authored offline source protocol comparison; no new license grant.
from pathlib import Path
import json
from check_route import check,module,ROOT,HERE,m

def verify(result=None):
 result=check() if result is None else result
 reader=module(ROOT/'public/sfc-normal-attack-selection-plan/verify_sources.py','main_asset_reader')
 _,asset=reader.read_map_effect(ROOT/'private/decoded/SRW3_UI_20261013.bin')
 model=m.Model((ROOT/'private/project/disc/SLPS_025.30').read_bytes(),asset)
 checks=0;cases=[]
 def need(ok,why):
  nonlocal checks
  checks+=1
  if not ok:raise ValueError(why)
 for row in result['results']:
  script=int(row['script'],16)
  need(not row.get('model_error') and not row.get('unresolved') and not row.get('unknown_return') and bool(row.get('returns')),'callee unresolved '+hex(script))
  observed=set()
  for terminal in row['terminals']:
   need(terminal['raw'] is not None and terminal['operand'] is not None,'callee terminal facts '+hex(script))
   for raw in map(lambda x:int(x,16),terminal['raw']):
    for ptr in map(lambda x:int(x,16),terminal['operand']):observed.add((raw,ptr))
  for raw,ptr in sorted(observed):
   if row['kind'] in ('branch_context','branch_menu','branch','probe') and raw!=int(row['v2_expected'],16):continue
   evaluated=model.evaluate(0x80069af4,script,known={(0x8013bf78,4):ptr},entry_regs={2:raw,16:0x80010490,17:0x8011dc08},stops=(0x80069ad4,0x80069d48))
   need(not evaluated['unresolved'] and not evaluated['opaque_calls'] and not evaluated['source_break_paths'],'main protocol unresolved')
   mode=raw>>12
   if raw==0:next_script=script;operand=ptr;opcode=model.raw(script,1)[0];stop=0x80069d48
   else:
    need(mode in (5,6,8,13,15),'unsupported main mode')
    if mode==5:
     field=ptr+(raw&4095);next_script=field+int.from_bytes(model.raw(field,2),'little',signed=True)
    elif mode in (6,13):next_script=ptr+(raw&4095)
    else:next_script=ptr
    need(model.raw(next_script,1) is not None,'next source bounds '+hex(script)+' '+hex(raw)+' '+hex(next_script))
    operand=next_script+1;opcode=model.raw(next_script,1)[0];stop=0x80069d48 if mode in (8,13) else 0x80069ad4
   facts={(x['stop'],tuple(x['operand'] or ()),tuple(x['opcode'] or ())) for x in evaluated['terminals']}
   need(facts=={(hex(stop),(hex(operand),),(opcode,))},'main continuation disagreement '+hex(script)+' '+hex(raw))
   if raw==int(row['v2_expected'],16) and int(row['v2_next'],16):need(next_script==int(row['v2_next'],16),'chosen finite next edge '+hex(script))
   cases.append({'script':hex(script),'raw':hex(raw),'callee_operand':hex(ptr),'next_script':hex(next_script),'next_operand':hex(operand),'yield':stop==0x80069d48})
  if row['kind']=='fixed':
   expected={int(row['v2_expected'],16)}
   if script in (0x80011cdd,0x80011cdf):expected.add(0)
   need({int(v,16) for v in row['returns']}==expected,'unexpected fixed v2 mismatch '+hex(script))
  # This verifies the chosen v2 finite edge using a source-evaluated operand,
  # not the byte-length heuristic that caused earlier compensating mistakes.
  expected=int(row['v2_expected'],16)
  if expected:
   need(any(c['script']==hex(script) and c['raw']==hex(expected) for c in cases),'v2 declared raw absent '+hex(script))
 need(result['nodes']==199,'finite node count')
 return {'schema':'ordinary-dispatch-main-contract-v3','source_evaluated_nodes':199,'checks':checks,'main_cases':len(cases),'no_guest_execution':True,'opaque_helpers_proven':False,'native_ready':False,'cases':cases}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
