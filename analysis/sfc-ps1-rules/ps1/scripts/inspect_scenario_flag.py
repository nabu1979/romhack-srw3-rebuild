# SPDX-License-Identifier: MIT
"""Find only the established flag68-set encoding candidate in a local supplied
THIRD/3_SCE.BIN; hashes/offsets only, not scripts or a complete archive listing.
Byte-pattern membership is not proof of VM instruction boundary or reachability.
"""
import argparse,hashlib,json,struct
from pathlib import Path
SHA='7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
def inspect(path):
 b=Path(path).read_bytes()
 if len(b)!=684344 or hashlib.sha256(b).hexdigest()!=SHA:raise ValueError('Unestablished scenario input')
 n=struct.unpack_from('<I',b)[0]//8
 spans=[]
 for i in range(n):
  s=i*8+struct.unpack_from('<I',b,i*8)[0];e=i*8+4+struct.unpack_from('<I',b,i*8+4)[0]
  if not n*8<=s<=e<=len(b):raise ValueError('Invalid archive span')
  spans.append((s,e))
 matches=[];pos=-1
 while (pos:=b.find(bytes((0xd0,0,68,0)),pos+1))>=0:
  for i,(s,e) in enumerate(spans):
   if s<=pos<e:matches.append({'file_offset':hex(pos),'block':i,'block_start':hex(s),'relative_offset':hex(pos-s)})
 return {'input_sha256':SHA,'bytes':len(b),'block_count_inferred':n,
  'candidate_instruction_encoding':'D0 00 44 00','matches':matches,
  'confidence':'pattern candidates only; VM boundary, scenario name and reachability not proven'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('scenario_bin');p.add_argument('--output');a=p.parse_args();text=json.dumps(inspect(a.scenario_bin),indent=2)+'\n'
 if a.output:Path(a.output).write_text(text)
 else:print(text,end='')
