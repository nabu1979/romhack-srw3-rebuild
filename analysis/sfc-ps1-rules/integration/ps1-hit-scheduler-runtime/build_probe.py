# SPDX-License-Identifier: MIT
"""Build a private fixture preserving original scheduler, initializer and BIOS thunks.
The generated PS-X EXE contains copyrighted input bytes and MUST NOT be published.
"""
import argparse,pathlib,hashlib,struct,json
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sha=hashlib.sha256(src).hexdigest();assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
entry=0x80160000;table=0x8015d730;out=0x801e0000;target=0x8007c798;init=0x8007c730;srand=0x8010a800
cases=[]
for i in range(32):
 cases.append({'army':0,'rate':50,'group':'same bucket sequence'})
 if i%2==0:cases.append({'army':1,'rate':50,'group':'interleaved separate army'})
 if i%4==0:cases.append({'army':0,'rate':40,'group':'interleaved adjacent bucket'})
for rate,count in [(5,8),(6,24),(95,24),(96,8),(0,4),(100,4)]:
 cases += [{'army':2,'rate':rate,'group':'boundary'} for _ in range(count)]
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def li(r,v):imm(13,r,0,v)
def nop():emit(0)
emit(0x40806000);nop();nop();addr(28,0x8013bcf0);addr(17,out)
# Surround the scheduler matrix with synthetic guard words.
addr(16,table);addr(8,0xa55aa55a)
for off in list(range(-16,0,4))+list(range(396,412,4)):imm(43,8,16,off)
for army in range(4):
 for bucket in range(9):
  li(4,army);li(5,bucket);emit(3<<26|(init>>2&0x3ffffff));nop()
li(4,1);emit(3<<26|(srand>>2&0x3ffffff));nop()
for i,c in enumerate(cases):
 li(4,c['army']);li(5,c['rate']);emit(3<<26|(target>>2&0x3ffffff));nop()
 c['return_pc']=entry+len(words)*4;imm(43,2,17,4*i)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:]);payload.extend(bytes(entry-load-len(payload)));payload.extend(b''.join(struct.pack('<I',x) for x in words));payload.extend(bytes((-len(payload))%2048))
header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,0x801ff000,0)
fixture=bytes(header)+payload;a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture)
rand_returns=[]
for pc in range(target,0x8007cc60,4):
 w=struct.unpack_from('<I',src,pc-load+2048)[0]
 if w==(3<<26|(0x8010a7f0>>2&0x3ffffff)):rand_returns.append(pc+8)
manifest={'source_sha256':sha,'fixture_sha256':hashlib.sha256(fixture).hexdigest(),'entry':entry,'target':target,'initializer':init,'done':done,'table':table,'matrix_bytes':396,'rand_returns':rand_returns,'original_payload_unchanged':bytes(payload[:size])==src[2048:],'original_entry_executed':False,'seed':1,'cases':cases}
(a.output/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
lua='return {done='+str(done)+',target='+str(target)+',table='+str(table)+',rand_returns={'+','.join(map(str,rand_returns))+'},cases={\n'
for c in cases:lua+='{army='+str(c['army'])+',rate='+str(c['rate'])+',return_pc='+str(c['return_pc'])+'},\n'
(a.output/'probe-cases.lua').write_text(lua+'}}\n');print(json.dumps({'cases':len(cases),'fixture_bytes':len(fixture),'done':hex(done),'rand_returns':[hex(x) for x in rand_returns]},indent=2))
