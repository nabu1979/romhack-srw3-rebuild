#!/usr/bin/env python3
# Private authored source assertions; no new license grant.
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def verify():
 n=0
 def need(ok,why):
  nonlocal n;n+=1
  if not ok:raise ValueError(why)
 p=json.loads((HERE/'source-pins.json').read_text())
 for name,h in p['files'].items():need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,'dependency '+name)
 b=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 def data(a,n):return b[a-0x8000f800:a-0x8000f800+n]
 def w(a):return int.from_bytes(data(a,4),'little')
 for s in p['spans']:
  a,z=int(s['begin'],16),int(s['end_exclusive'],16);need(hashlib.sha256(data(a,z-a)).hexdigest()==s['sha256'],'span '+s['name'])
 need(w(0x801227a0+18*4)==0x80098efc,'Wait menu capability')
 need(w(0x8011dc08+0xd1*4)==0x800b2040,'D1 dispatcher')
 need(w(0x80122a14)==0x800b2084 and w(0x80122a18)==0x800b209c,'D1 save and restore')
 need(data(0x80011d89,3)==bytes((0x89,2,1)),'manual secondary selected writer')
 need(data(0x80011e4f,2)==bytes((0x89,4)),'ordinary producer command')
 need(data(0x80011eee,2)==bytes((0x89,5)),'ordinary commit command')
 need(w(0x80122770)==0x8009426c and w(0x80122774)==0x800957a8,'ordinary indirect producer/commit')
 src=(ROOT/'public/sfc-production-action-runtime-v7/runtime_bridge.cpp').read_text()
 need('extern "C" int srw_sfc_rifle_admit(CPUState*) noexcept {stop("admit","unsupported-battle");}' in src,'unconditional production admission reject')
 recipe=(ROOT/'public/sfc-owned-trial/prepare_owned_source.py').read_text()
 need('insert_at(a, slice_anchor("8009426C", 33), ADMIT, True, "admission slice")' in recipe,'before original first producer instruction')
 return {'source_checks':n,'guest_execution':False,'save_inputs':False,'all_ai_routes_proven':False,'battle_authority':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
