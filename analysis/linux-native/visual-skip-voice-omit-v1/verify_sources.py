#!/usr/bin/env python3
"""Static original-source consistency; no original words are emitted."""
from pathlib import Path
import hashlib,json,re,struct
H=Path(__file__).resolve().parent;R=H.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(b,m):
 if not b:raise ValueError(m)
boot=R/'private/project/disc/SLPS_025.30';data=boot.read_bytes()
require(sha(boot)=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','BOOT identity')
load,size=struct.unpack_from('<II',data,0x18)
ranges={115:[(0x80055410,0x80055468)],122:[(0x80069824,0x80069850)],124:[(0x8006f9ec,0x8006fa24)],126:[(0x80074818,0x80074870)],155:[(0x800cc6f8,0x800cc7a0)],158:[(0x800d3dec,0x800d4100)],159:[(0x800d7038,0x800d70c8)]}
pins={str(boot.relative_to(R)):sha(boot)};seen={};counts={}
for shard,spans in ranges.items():
 p=R/f'private/project/generated/SLPS_025.30_full_{shard}.c';pins[str(p.relative_to(R))]=sha(p);hits=0
 for a,w in re.findall(r'/\* 0x([0-9A-Fa-f]+): 0x([0-9A-Fa-f]+) \*/',p.read_text()):
  a,w=int(a,16),int(w,16)
  if not any(lo<=a<hi for lo,hi in spans):continue
  require(load<=a<load+size,'instruction outside BOOT')
  require(struct.unpack_from('<I',data,0x800+a-load)[0]==w,'source consistency mismatch')
  require(a not in seen or seen[a]==w,'alias instruction mismatch');seen[a]=w;hits+=1
 require(hits>0,'empty source range');counts[str(shard)]=hits
result={'schema':'srw-voice-omit-source-proof-v1','static_original_source_only':True,'guest_execution':False,'new_guest_reads':False,'pins':pins,'reviewed_ranges':{str(k):[[hex(a),hex(b)] for a,b in v] for k,v in ranges.items()},'instruction_comment_occurrences':counts,'unique_instruction_words_matched':len(seen),'mismatches':0,'original_bytes_published':False,'scope':'Producer/callee clobbers, renderer-before-use chain, terminal pointer and original cleanup; control-flow/liveness reasoning is documented separately.'}
(H/'source-validation.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS static source consistency',len(seen),'unique instruction words; no original bytes emitted')
