# SPDX-License-Identifier: MIT
"""Hash-gated, bounded script-entry walk. Not a complete scenario VM decoder."""
from pathlib import Path
import argparse,struct,json,hashlib
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA='7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
# argument bytes include subopcode where present; returns checked in original MIPS.
RULES={
 (0x00,None):(0,0x80069848),(0x01,None):(0,0x8006a2a8),(0x02,None):(0,0x8006a2c4),
 (0x0a,None):(2,0x80069fe4),(0xa5,None):(1,0x800ef3ac),(0xa6,None):(7,0x800ef33c),
 (0xa1,0):(2,0x800eedc4),(0xa1,2):(2,0x800ef764),
 (0x60,0):(4,0x800dbd94),(0x60,5):(1,0x800dbf04),
 (0xa0,1):(1,0x800eedf0),(0xa0,3):(7,0x800eefac),(0xa0,4):(5,0x800ef014),
 (0xd0,0):(3,0x800b9e6c),
}
# Exact raw return instructions/addresses establish lengths. Wait/yield variants
# have the same argument advance or return 0 to retry; no conditional jump here.
RETURN_GATES={0x8006984c:0x34028000,0x8006a2c0:0x3402f000,0x8006a2dc:0x3402f000,
 0x8006a03c:0x3402d002,0x800ef4cc:0x24026001,0x800ef3a0:0x24026007,0x800ef784:0x24026002,
 0x800ef77c:0x3402d002,0x800eede4:0x24026002,0x800dbddc:0x24026004,
 0x800dbf18:0x24026001,0x800eee0c:0x24026001,0x800ef008:0x24026007,
 0x800ef070:0x24026005,0x800b9e94:0x24026003}
def inspect(exe,scenario):
 x=Path(exe).read_bytes();b=Path(scenario).read_bytes()
 if hashlib.sha256(x).hexdigest()!=EXE_SHA or hashlib.sha256(b).hexdigest()!=SCE_SHA:raise ValueError('Input revision mismatch')
 for a,w in RETURN_GATES.items():assert struct.unpack_from('<I',x,a-0x80010000+2048)[0]==w,hex(a)
 u=lambda p:struct.unpack_from('<I',b,p)[0]
 block=64;start=block*8+u(block*8);end=block*8+4+u(block*8+4)
 entry=start+8+u(start+8);p=entry;rows=[]
 while len(rows)<64:
  op=b[p];sub=b[p+1] if op in (0xa0,0xa1,0x60,0xd0) else None
  args,handler=RULES[(op,sub)];q=p+1+args
  assert q<=end
  row={'offset':hex(p),'block_relative':hex(p-start),'opcode':hex(op),'subopcode':sub,'argument_bytes':args,'handler':hex(handler),'next_offset':hex(q)}
  rows.append(row)
  if op==0xd0:
   row['flag_index']=struct.unpack_from('<H',b,p+2)[0];break
  p=q
 else:raise AssertionError('Bound exceeded')
 assert rows[-1]['offset']=='0x99c99' and rows[-1]['flag_index']==68
 spans={hex(a):{'word':hex(w),'sha256':hashlib.sha256(x[a-0x80010000+2048:a-0x80010000+2052]).hexdigest()} for a,w in RETURN_GATES.items()}
 return {'source_exe_sha256':EXE_SHA,'scenario_sha256':SCE_SHA,'block':block,'entry_index':2,'entry_offset':hex(entry),'entry_relative':hex(entry-start),'walk':rows,'instruction_length_gates':spans,
  'result':'flag68 set is on a decoded boundary 52 bytes after self-relative entry2 of archive block64',
  'limits':['No claim block64 is a numbered playable stage','Entry2 selection/caller and story reachability not yet established','Some commands can yield/retry pending renderer/audio state; no wall-clock reachability claim','Block1 remains pattern candidate; this decoder intentionally does not silently guess unknown instructions']}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('scenario');p.add_argument('--output',required=True);a=p.parse_args();d=inspect(a.exe,a.scenario);Path(a.output).write_text(json.dumps(d,indent=2)+'\n');print(d['result'])
