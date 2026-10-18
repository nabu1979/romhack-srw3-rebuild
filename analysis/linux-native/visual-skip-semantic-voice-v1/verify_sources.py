#!/usr/bin/env python3
"""Source-only checks. No saved/live RAM, guest execution or media export."""
from pathlib import Path
import hashlib,json,re,struct
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BOOT=ROOT/'private/project/disc/SLPS_025.30'
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def verify():
 require(sha(BOOT)==BOOT_SHA,'BOOT source identity');data=BOOT.read_bytes()
 def bytes_at(a,n):
  p=a-0x80010000+0x800;require(p>=0x800 and p+n<=len(data),'source interval');return data[p:p+n]
 def u(a,n):return int.from_bytes(bytes_at(a,n),'little')
 source=(HERE/'voice_guard.cpp').read_text()
 binding=re.search(r'constexpr Word Bindings\[\] = \{(.*?)\n\};',source,re.S).group(1)
 words=[tuple(int(x,0) for x in row) for row in re.findall(r'\{(0x[0-9A-F]+), (0x[0-9A-F]+|0)\}',binding)]
 command=re.search(r'constexpr Command Commands\[\] = \{(.*?)\n\};',source,re.S).group(1)
 rows=[tuple(int(x,0) for x in row) for row in re.findall(r'\{(0x[0-9A-F]+), (\d+), (\d+), (\d+), (\d+)\}',command)]
 require(len(words)==8 and len(rows)==10,'exact stable SDK field shape')
 for c,*values in rows:
  words.extend((base+4*c,v) for base,v in zip([0x8012570C,0x8012578C,0x8012580C,0x8012588C],values))
 require(len(words)==48 and len({a for a,v in words})==48,'48 distinct SDK words')
 require(all(u(a,4)==v for a,v in words),'SDK expected values source match')
 require(u(0x8010c304,2)==387,'voice count')
 boundaries=[u(0x8010c306+2*i,2) for i in range(388)]
 require(boundaries[0]==0 and boundaries[-1]==9828 and boundaries==sorted(boundaries),'voice index closure')
 maxend=0;maxgroup=max(b-a for a,b in zip(boundaries,boundaries[1:]));minduration=999;maxduration=0
 for i in range(9828):
  r=bytes_at(0x8010c610+5*i,5);duration=(r[4]>>2)+((r[1]&0xe0)<<1)+((r[0]&0x80)<<2);relative=r[2]+(r[3]<<8)+((r[4]&3)<<16)
  require(1<=duration<=512 and relative+32*duration<=155977,'voice row arithmetic closure')
  maxend=max(maxend,relative+32*duration);minduration=min(minduration,duration);maxduration=max(maxduration,duration)
 require(maxend==155977 and maxgroup==102 and minduration==1 and maxduration==512,'fixed source maxima')
 return {'schema':'srw-original-xa-source-validation-v1','guest_execution':False,'saved_state_read':False,'sdk_words':48,'voice_groups':387,'voice_rows':9828,'all_source_bounds_pass':True,'boot_sha256':BOOT_SHA,'authored_source_sha256':sha(HERE/'voice_guard.cpp'),'verifier_sha256':sha(__file__)}
if __name__=='__main__':
 result=verify();(HERE/'source-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
