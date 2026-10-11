# SPDX-License-Identifier: MIT
"""Private executable fixture from the supplied EXE; never distribute the output EXE.

Original payload bytes are loaded at their normal address, but the retail entry
is never run. An original harness calls six small, identified arithmetic helpers.
"""
import argparse,hashlib,json,pathlib,struct
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
source=a.source_exe.read_bytes();sha=hashlib.sha256(source).hexdigest()
assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
assert source[:8]==b'PS-X EXE'
load,size=struct.unpack_from('<II',source,0x18);assert load==0x80010000 and len(source)==0x800+size
entry=0x80150000;state=0x801d0000;out=0x801e0000
helpers=[('move',0x800b8a5c,0x34,0x24,1,99),('mobility',0x800b8a90,0x34,0x22,2,999),('hp',0x800b8ac4,0x38,0x1a,2,65000),('en',0x800b8afc,0x34,0x1c,2,999),('armor',0x800b8b30,0x38,0x1e,2,65535),('limit',0x800b8b68,0x34,0x20,2,999)]
cases=[];provenance=[]
for name,pc,length,offset,width,cap in helpers:
 code=source[0x800+pc-load:0x800+pc-load+length]
 provenance.append(dict(name=name,address=hex(pc),length=length,sha256=hashlib.sha256(code).hexdigest(),field_offset=hex(offset),field_width=width,cap=cap))
 for base,delta in [(0,0),(0,1),(2,3),(cap-1,1),(cap-1,2),(cap,1),(cap,0),((1<<(8*width))-1,0),((1<<(8*width))-1,1)]:
  cases.append(dict(name=name,pc=pc,offset=offset,width=width,cap=cap,base=base,delta=delta,expected=base if delta==0 else min(base+delta,cap)))
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def li(r,v):imm(13,r,0,v)
def nop():emit(0)
emit(0x40806000);nop();nop() # IRQ off; no retail entry/BIOS calls in helper tests.
addr(16,state);addr(17,out)
for index,c in enumerate(cases):
 addr(8,0xa5a5a5a5)
 for offset in range(0,64,4):imm(43,8,16,offset)
 li(8,c['base']);imm(40 if c['width']==1 else 41,8,16,c['offset'])
 emit(16<<21|4<<11|0x21);li(5,c['delta'])
 emit(3<<26|(c['pc']>>2&0x3ffffff));nop()
 for offset in range(0,64,4):
  imm(35,8,16,offset);nop();imm(43,8,17,index*64+offset)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
code=b''.join(struct.pack('<I',w) for w in words)
payload=bytearray(source[0x800:]);payload.extend(bytes(entry-load-len(payload)));payload.extend(code)
payload.extend(bytes((-len(payload))%0x800))
header=bytearray(0x800);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0,load,len(payload));struct.pack_into('<II',header,0x30,0x801ff000,0)
a.output.mkdir(parents=True,exist_ok=True);fixture=bytes(header)+payload
(a.output/'probe.exe').write_bytes(fixture)
manifest=dict(source_sha256=sha,fixture_sha256=hashlib.sha256(fixture).hexdigest(),source_entry_executed=False,load=hex(load),entry=hex(entry),done=hex(done),results_address=hex(out),case_stride=64,helpers=provenance,cases=cases)
(a.output/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
lua='return {done='+str(done)+',out='+str(out)+',cases={\n'
for c in cases:lua+='{'+','.join(k+'='+json.dumps(v) for k,v in c.items())+'},\n'
lua+='}}\n';(a.output/'probe-cases.lua').write_text(lua)
print(json.dumps({'case_count':len(cases),'fixture_bytes':len(fixture),'done':hex(done),'fixture_sha256':manifest['fixture_sha256']},indent=2))
