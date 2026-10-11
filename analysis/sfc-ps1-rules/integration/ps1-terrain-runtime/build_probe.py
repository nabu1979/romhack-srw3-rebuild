# SPDX-License-Identifier: MIT
"""Create a private, original-helper fixture. Never publish its derived EXE."""
import argparse,pathlib,hashlib,struct,json
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sha=hashlib.sha256(src).hexdigest();assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
entry=0x80160000;state=0x801d0000;out=0x801e0000;target=0x8007bc0c;mode_address=0x80150391
cases=[];factors=[0,60,80,100,120]
for mode in [0,7,8,9]:
 for robot in range(5):
  for pilot in range(5):
   sr,sp=(robot+1)%5,(pilot+2)%5
   r,q=(robot,pilot) if mode==0 else (sr,sp)
   expected=0 if r==0 or q==0 else factors[(r+q)//2]
   cases.append(dict(mode=mode,robot_rank=robot,pilot_rank=pilot,other_robot_rank=sr,other_pilot_rank=sp,robot_word=(robot<<18)|(sr<<21),pilot_word=(pilot<<6)|(sp<<9),expected=expected))
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def li(r,v):imm(13,r,0,v)
def nop():emit(0)
emit(0x40806000);nop();nop();addr(16,state);addr(17,out);addr(28,0x8013bcf0)
for i,c in enumerate(cases):
 for off in range(0,128,4):imm(43,0,16,off)
 addr(8,c['robot_word']);imm(43,8,16,0x24)
 addr(8,c['pilot_word']);imm(43,8,16,0x68)
 addr(9,mode_address);li(8,c['mode']);imm(40,8,9,0)
 emit(16<<21|4<<11|0x21);imm(9,5,16,64);li(6,0);li(7,0)
 emit(3<<26|(target>>2&0x3ffffff));nop()
 imm(43,2,17,i*12)
 imm(35,8,16,0x24);nop();imm(43,8,17,i*12+4)
 imm(35,8,16,0x68);nop();imm(43,8,17,i*12+8)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:]);payload.extend(bytes(entry-load-len(payload)));payload.extend(b''.join(struct.pack('<I',x) for x in words));payload.extend(bytes((-len(payload))%2048))
header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,0x801ff000,0)
fixture=bytes(header)+payload;a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture)
manifest=dict(source_sha256=sha,fixture_sha256=hashlib.sha256(fixture).hexdigest(),entry=hex(entry),target=hex(target),done=hex(done),results_address=hex(out),original_entry_executed=False,mode_field_address=hex(mode_address),mode_parameter=0,cases=cases)
(a.output/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
lua='return {done='+str(done)+',out='+str(out)+',cases={\n'
for c in cases:lua+='{'+','.join(k+'='+str(v) for k,v in c.items())+'},\n'
(a.output/'probe-cases.lua').write_text(lua+'}}\n');print(json.dumps({'cases':len(cases),'fixture_bytes':len(fixture),'done':hex(done)},indent=2))
