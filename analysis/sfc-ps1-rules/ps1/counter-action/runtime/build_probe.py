# SPDX-License-Identifier: MIT
"""Build private fixture executing original decision and hit-tail blocks.

No original instruction is replaced. Inputs are already-computed half-hit and
half-damage values. A second group runs the original hit tail8007B500..B594.
The full hit/damage callees and whole AI are NOT executed here.
"""
import argparse,hashlib,json,pathlib,struct
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sha=hashlib.sha256(src).hexdigest();assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
entry=0x80160000;target=0x8007c69c;state=0x801d0000;out=0x801e0000;stack=0x801ff000
cases=[]
for rate in (0,50,64,65,75,76,99,100):
 for hp,damage in ((0,10),(10,10),(100,10),(100,69),(100,70),(100,71),(100,99),(100,100),(100,101),(101,71),(101,72),(65000,64999)):
  defend=damage<hp and (rate>=76 or (rate>=65 and damage*100//hp<71))
  cases.append(dict(half_hit=rate,half_damage=damage,hp=hp,expected=0xfc if defend else 0xfd))
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def li(r,v):imm(13,r,0,v)
def nop():emit(0)
emit(0x40806000);nop();nop();addr(19,state);addr(20,out);addr(28,0x8013bcf0)
addr(8,0xa55aa55a)
for off in range(0,64,4):imm(43,8,19,off)
addr(9,0x8013bd2c);imm(43,19,9,0)
for i,c in enumerate(cases):
 addr(29,stack-32);li(8,c['hp']);imm(41,8,19,0x16)
 # Supply the saved registers and return slot expected by the original epilogue.
 for r,off in ((16,16),(17,20),(18,24)):imm(43,0,29,off)
 li(16,c['half_hit']);li(2,c['half_damage'])
 # addr() two words, sw one, jal+nop two => continuation in 20 bytes.
 continuation=entry+4*(len(words)+5)
 addr(31,continuation);imm(43,31,29,28)
 emit(3<<26|(target>>2&0x3ffffff));nop()
 assert entry+len(words)*4==continuation
 imm(43,2,20,i*12)
 imm(37,8,19,0x16);nop();imm(43,8,20,i*12+4)
 imm(43,29,20,i*12+8)
hitcases=[];unit=state+0x100;hitout=out+0x2000
addr(9,0x8013bd28);addr(8,unit);imm(43,8,9,0)
for raw in (-1,0,1,99,100,101,129,130,149,150,151,152,199,200,201,300):
 for evade in (0,1):
  for spirit in (0,0x80000,0x2000000,0x2080000):
   value=max(raw,0)
   if spirit&0x2000000:value//=2
   if evade:value//=2
   value=100 if spirit&0x80000 else min(value,100)
   c=dict(raw_hit=raw,evade=evade,spirit=spirit,expected=value);hitcases.append(c)
   addr(29,stack-1008)
   for r in range(16,23):imm(43,r,29,976+(r-16)*4)
   addr(8,unit);addr(9,spirit);imm(43,9,8,8)
   addr(16,raw&0xffffffff);li(20,0);li(22,128 if evade else 0);addr(2,(raw<<16)&0xffffffff)
   continuation=entry+4*(len(words)+5)
   addr(31,continuation);imm(43,31,29,1004)
   emit(3<<26|(0x8007b500>>2&0x3ffffff));nop()
   assert entry+len(words)*4==continuation
   addr(8,hitout);imm(43,2,8,(len(hitcases)-1)*12)
   addr(9,unit);imm(35,10,9,8);nop();imm(43,10,8,(len(hitcases)-1)*12+4)
   imm(43,29,8,(len(hitcases)-1)*12+8)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:]);payload.extend(bytes(entry-load-len(payload)));payload.extend(b''.join(struct.pack('<I',x) for x in words));payload.extend(bytes((-len(payload))%2048))
header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,stack,0)
fixture=bytes(header)+payload;a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture)
manifest=dict(source_sha256=sha,fixture_sha256=hashlib.sha256(fixture).hexdigest(),entry=hex(entry),target=hex(target),done=hex(done),results_address=hex(out),original_entry_executed=False,original_payload_unchanged=fixture[2048:2048+size]==src[2048:],scope='Original decision block8007C69C..C72C and hit tail8007B500..B594; synthetic boundary inputs, not full AI or combat execution',cases=cases,hit_tail_cases=hitcases)
(a.output/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
lua='return {done='+str(done)+',out='+str(out)+',state='+str(state)+',stack='+str(stack)+',cases={\n'
for c in cases:lua+='{'+','.join(k+'='+str(v) for k,v in c.items())+'},\n'
lua+='},hitout='+str(hitout)+',hitcases={\n'
for c in hitcases:lua+='{'+','.join(k+'='+str(v) for k,v in c.items())+'},\n'
(a.output/'probe-cases.lua').write_text(lua+'}}\n')
print(json.dumps({'cases':len(cases),'hit_tail_cases':len(hitcases),'done':hex(done),'original_payload_unchanged':manifest['original_payload_unchanged']}))
