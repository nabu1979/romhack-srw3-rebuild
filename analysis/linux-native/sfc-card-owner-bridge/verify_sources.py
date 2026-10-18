#!/usr/bin/env python3
"""Read-only source identities and bounded original control-flow assertions."""
import hashlib,json,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
e=json.loads((HERE/'source-evidence.json').read_text());checks=0

def check(ok,why):
 global checks
 if not ok:raise SystemExit('source mismatch: '+why)
 checks+=1
for name,digest in e['files'].items():check(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name)
b=(ROOT/'private/project/disc/SLPS_025.30').read_bytes();BASE=0x8000f800
for s in e['boot_spans']:
 a,z=int(s['start'],16),int(s['end_exclusive'],16);check(hashlib.sha256(b[a-BASE:z-BASE]).hexdigest()==s['sha256'],s['start'])
def u(a,n=1):return int.from_bytes(b[a-BASE:a-BASE+n],'little')
def target(a,width=2):return a+int.from_bytes(b[a-BASE:a-BASE+width],'little',signed=True)
for address,opcode,destination,width in [(0x80010ff1,6,0x80016e39,4),(0x80010ffe,5,0x800136c4,2),(0x8001100b,3,0x80010628,2),(0x8001062c,3,0x80016c01,2),(0x80016db0,5,0x8001699d,2),(0x80016dbd,6,0x800137de,4),(0x80016dc5,5,0x800164d0,2),(0x80016dc8,4,0x80010b8d,4),(0x80010cf9,5,0x80012dba,2)]:
 check(u(address)==opcode and target(address+1,width)==destination,'relative edge '+hex(address))
for address,sub,param in [(0x80016ece,7,0),(0x80016ed5,0x16,None),(0x80016ee0,0x14,1),(0x80016eea,8,0),(0x80016a0f,7,0),(0x80016a16,0x13,0)]:
 check(u(address)==0xd and u(address+1)==sub and (param is None or u(address+2)==param),'card command '+hex(address))
check(u(0x8006ce40,4)==0x24026002,'normal serializer returns6002')
check(u(0x8006c478,4)==0x24026006,'writer success6006')
check(u(0x80016ef1)==0x11 and u(0x80016ef2)==0 and u(0x80016ef3)==8,'save success return')
check(u(0x80013729)==0x11 and u(0x8001372a)==0 and u(0x8001372b)==8,'semantic no')
check(u(0x80010d04)==0x52 and u(0x80010d05)==0 and u(0x80010d06)==1 and u(0x80010d07)==0x7f,'normal input boundary')
check(u(0x8011e06c+0x25*4,4)==0x8006e3cc,'save /25 target')
check(u(0x80010614,4)==0x80010618,'indexed script call table')
check(u(0x8006ceac,4)>>26==36 or u(0x8006ceb8,4)>>26==40,'save bookkeeping original writer')
main=(ROOT/'private/sfc-gundam-rifle-native-o2-v3/main.cpp').read_text()
check(main.count('srw_sfc_rifle_reset();')==2,'base main has two reset calls')
print('PASS',checks,'source-only identity/control-flow checks')
