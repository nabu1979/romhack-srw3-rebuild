# SPDX-License-Identifier: MIT
"""Exercise the unmodified VM flag-set route using a self-authored tiny script."""
import pathlib,argparse,struct,json,hashlib
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sha=hashlib.sha256(src).hexdigest();assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
entry=0x80160000;state=0x801d0000;script=0x801d0200;out=0x801e0000;stride=272
cases=[dict(index=i,initial=b,expected=b|(1<<(7-(i&7)))) for i,b in [(67,0),(68,0),(69,0),(68,255),(67,8),(68,0xa5)]]
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def li(r,v):imm(13,r,0,v)
def nop():emit(0)
def store(a,v):addr(8,a);addr(9,v);imm(43,9,8,0)
def call(target):emit(3<<26|(target>>2&0x3ffffff));nop()
emit(0x40806000);nop();nop();addr(16,state);addr(17,out);addr(28,0x8013bcf0)
store(0x8013bd3c,state)
for n,c in enumerate(cases):
 addr(8,0xa5a5a5a5)
 for off in range(0,256,4):imm(43,8,16,off)
 li(8,c['initial']);imm(40,8,16,0xa8)
 store(script,(c['index']<<16)|0x00d0);store(script+4,0x0e)
 store(0x8013bf78,script+1);store(0x8013bf7c,0xd0);store(0x8013bfa0,0)
 call(0x80069aac) # Own D0 00 index16; then 0E yield. All VM/handler bytes original.
 li(4,68);call(0x800697f8)
 imm(43,2,17,n*stride+256)
 for j,global_address in enumerate([0x8013bf78,0x8013bf7c,0x8013bfa0]):
  addr(8,global_address);imm(35,9,8,0);nop();imm(43,9,17,n*stride+260+j*4)
 for off in range(0,256,4):imm(35,8,16,off);nop();imm(43,8,17,n*stride+off)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:]);payload.extend(bytes(entry-load-len(payload)));payload.extend(b''.join(struct.pack('<I',w) for w in words));payload.extend(bytes((-len(payload))%2048))
header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,0x801ff000,0)
fixture=bytes(header)+payload;a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture)
assert fixture[2048:2048+size]==src[2048:]
regions={name:{'address':hex(pc),'length':n,'sha256':hashlib.sha256(src[pc-load+2048:pc-load+2048+n]).hexdigest()} for name,pc,n in [('vm',0x80069aac,0x2b4),('dispatch_d0',0x800b9e28,0x44),('set_handler',0x800b9e6c,0x34),('setter',0x800ba49c,0x44),('getter',0x800697f8,0x2c)]}
m=dict(source_sha256=sha,fixture_sha256=hashlib.sha256(fixture).hexdigest(),original_payload_unchanged=True,source_entry_executed=False,entry=hex(entry),done=hex(done),script_address=hex(script),result_stride=stride,regions=regions,cases=cases)
(a.output/'probe-manifest.json').write_text(json.dumps(m,indent=2)+'\n')
lua=f'return {{done={done},out={out},stride={stride},expected_pc={script+6},cases={{\n'
for c in cases:lua+='{'+','.join(k+'='+str(v) for k,v in c.items())+'},\n'
(a.output/'probe-cases.lua').write_text(lua+'}}\n');print({'cases':len(cases),'done':hex(done)})
