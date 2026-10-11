# SPDX-License-Identifier: MIT
"""Read-only, hash-bound inspector for supplied SLPS-02530 PS-X EXE.

Outputs structural evidence and at most three small numerical samples per type.
Never extracts EXE payloads, artwork, text, or complete proprietary tables.
Addresses describe this exact supplied input, not all SLPS-02530 revisions.
"""
from pathlib import Path
import argparse, hashlib, json, struct
EXPECTED_SHA256='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
ROBOT_PTR=0x80021458
PILOT_PTR=0x80027e6c
WEAPON_PTR=0x8002bd58
GROWTH_PTR=0x80032a80
INCREMENT_PTR=0x80033d70
COST_PTR=0x80033d74
STATS={'limit':(0x20,0),'armor':(0x1c,1),'en':(0x22,2),'hp':(0x24,3),'dex':(0x1e,4)}
class Image:
 def __init__(self,path):
  self.b=Path(path).read_bytes(); self.sha256=hashlib.sha256(self.b).hexdigest()
  if self.sha256!=EXPECTED_SHA256:raise ValueError('Input hash differs; offsets are not established for this image')
  if self.b[:8]!=b'PS-X EXE':raise ValueError('Invalid EXE magic')
  self.base,self.length=struct.unpack_from('<II',self.b,0x18)
  if self.base!=0x80010000 or self.length!=1228800:raise ValueError('Unexpected load layout')
 def read(self,a,n):
  o=a-self.base+0x800
  if n<0 or o<0x800 or o+n>min(len(self.b),0x800+self.length):raise ValueError('Read outside declared payload')
  return self.b[o:o+n]
 def u8(self,a):return self.read(a,1)[0]
 def u16(self,a):return int.from_bytes(self.read(a,2),'little')
 def u32(self,a):return int.from_bytes(self.read(a,4),'little')
 def rel(self,table,index):
  if not 0<=index<=65535:raise ValueError('Resolver index outside uint16 range')
  entry=table+index*4;address=(entry+self.u32(entry))&0xffffffff;self.read(address,1);return address
 def offset(self,a):return hex(a-self.base+0x800)
 def table(self,ptr):
  base=self.u32(ptr); first=self.u32(base)
  if first%4:raise ValueError('Unaligned first payload offset')
  n=first//4
  if not 0<n<=4096:raise ValueError('Table bound exceeds inspection scope')
  addresses=[self.rel(base,i) for i in range(n)]
  if min(addresses)!=base+first:raise ValueError('First-offset count inference does not hold')
  return dict(pointer=hex(ptr),base=hex(base),file_offset=self.offset(base),slot_count=n,
   count_status='inferred from gap to first record, all entries bounds-checked',
   unique_records=len(set(addresses)),monotone=all(a<=b for a,b in zip(addresses,addresses[1:])),
   first_record=hex(min(addresses)),last_record=hex(max(addresses)),
   pointer_table_sha256=hashlib.sha256(self.read(base,n*4)).hexdigest())
 def robot(self,index):
  n=self.table(ROBOT_PTR)['slot_count']
  if not 0<=index<n:raise ValueError('Robot ID out of range')
  p=self.rel(self.u32(ROBOT_PTR),index)
  return dict(id=index,name_status='not decoded',address=hex(p),file_offset=self.offset(p),move=self.u8(p+0x18),
   **{s:self.u16(p+o) for s,(o,_) in STATS.items()})
 def pilot(self,index,levels=(1,2,10,50)):
  n=self.table(PILOT_PTR)['slot_count']
  if not 0<=index<n:raise ValueError('Pilot ID out of range')
  p=self.rel(self.u32(PILOT_PTR),index)
  # Selector order matches original 0x800B46C0 caller; semantic labels remain separate.
  offsets=(0xb,0xc,0xd,0x13,0xf,0x15,0x11)
  base=[self.u8(p+o) if i<2 else self.u16(p+o) for i,o in enumerate(offsets)]
  caps=[255,255,999,999,999,999,999]
  modes=[(self.u8(p+5+(i>>1)) >> (((i+1)&1)*4))&15 for i in range(7)]
  sums={}
  for level in levels:
   if not 1<=level<=99:raise ValueError('Only levels 1..99 are in bounded inspection scope')
   gains=[]
   for i,m in enumerate(modes):
    arr=self.rel(self.rel(self.u32(GROWTH_PTR),i),m)
    gains.append(sum(self.read(arr,level-1)))
   sums[str(level)]=dict(gains=gains,base_plus_growth_capped=[min(c,v+g) for c,v,g in zip(caps,base,gains)])
  return dict(id=index,name_status='not decoded',address=hex(p),file_offset=self.offset(p),
   selector_order=list(range(7)),base=base,growth_modes=modes,levels=sums,
   caveat='Base plus level growth only; later special-ability bonuses are excluded')
 def weapon(self,index):
  n=self.table(WEAPON_PTR)['slot_count']
  if not 0<=index<n:raise ValueError('Weapon ID out of range')
  p=self.rel(self.u32(WEAPON_PTR),index)
  return dict(id=index,name_status='not decoded',address=hex(p),file_offset=self.offset(p),
   base_power=self.u16(p+5),upgrade_type=self.u8(p+8)&15)
 def upgrades(self):
  inc=self.u32(INCREMENT_PTR);cost=self.u32(COST_PTR);out={}
  for s,(_,i) in STATS.items():
   vals=[self.u16(inc+20*i+2*j) for j in range(10)]
   fees=[self.u16(cost+20*i+2*j) for j in range(10)]
   out[s]={'gain_1':vals[0],'gain_total_5':sum(vals[:5]),'gain_total_10':sum(vals),
    'cost_1':fees[0],'cost_total_5':sum(fees[:5]),'cost_total_10':sum(fees)}
  return dict(increments_address=hex(inc),costs_address=hex(cost),stage_storage_bits=4,
   menu_cap={'flag_68_clear':5,'flag_68_set':10,'flag_meaning':'not established'},summary=out,
   increments_sha256=hashlib.sha256(self.read(inc,100)).hexdigest(),costs_sha256=hashlib.sha256(self.read(cost,100)).hexdigest())
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('--output');a=p.parse_args();im=Image(a.exe)
 report=dict(schema_version=1,exe_sha256=im.sha256,load_address=hex(im.base),ram_to_file='RAM - 0x80010000 + 0x800',
  tables={s:im.table(ptr) for s,ptr in [('robot',ROBOT_PTR),('pilot',PILOT_PTR),('weapon',WEAPON_PTR)]},
  robot_samples=[im.robot(i) for i in (1,2,3)],pilot_samples=[im.pilot(2)],weapon_samples=[im.weapon(1)],upgrades=im.upgrades())
 text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
 if a.output:Path(a.output).write_text(text)
 else:print(text,end='')
if __name__=='__main__':main()
