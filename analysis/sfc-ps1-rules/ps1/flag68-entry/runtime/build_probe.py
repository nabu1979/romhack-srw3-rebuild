# SPDX-License-Identifier: MIT
"""Private fixture for original E8 select/call handlers; no scenario is executed."""
import pathlib,argparse,struct,json,hashlib
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA='7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('scenario',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sce=a.scenario.read_bytes();assert hashlib.sha256(src).hexdigest()==EXE_SHA and hashlib.sha256(sce).hexdigest()==SCE_SHA
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
u=lambda b,o:struct.unpack_from('<I',b,o)[0]
start=512+u(sce,512);end=516+u(sce,516);assert (start,end)==(0x98dd0,0x9bf48)
entry=0x80160000;blockbase=0x80170000;state=0x801d0000;script=state+0x300;out=0x801e0000;stride=64
selected=blockbase+8+u(sce,start+8);assert selected==blockbase+0xe95
cases=[dict(selector=64,cached=c,flags=f,depth=d) for c,f,d in [(0,0,0),(64,0xffffffff,0),(74,0xa5a5a5a5,2),(255,0xf00,3),(64,0x100,1),(0,0xe00,4)]]
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def nop():emit(0)
def store(a,v):addr(8,a);addr(9,v);imm(43,9,8,0)
def call(t):emit(3<<26|(t>>2&0x3ffffff));nop()
def observe(n,off,a):addr(8,a);imm(35,9,8,0);nop();imm(43,9,17,n*stride+off)
emit(0x40806000);nop();nop();addr(16,state);addr(17,out);addr(28,0x8013bcf0)
store(0x8013bd3c,state);store(0x8013bd40,blockbase);store(script,0x0000ff02);store(script+4,0x0000fffa)
for n,c in enumerate(cases):
 addr(8,0xa5a5a5a5)
 for off in range(0,256,4):imm(43,8,16,off)
 imm(13,8,0,64);imm(40,8,16,0x12)
 store(0x80156488,0x12345678);store(0x801564a4,c['cached']<<24);store(0x801564ac,c['flags']);store(0x8013bf98,c['depth'])
 for j in range(6):store(0x80150d08+j*4,0xa5a5a5a5)
 store(0x8013bf78,script);call(0x800c02a8);imm(43,2,17,n*stride)
 for off,ga in [(4,0x80156488),(8,0x801564a4),(12,0x8013bf78),(16,0x8013bf98),(20,0x801564ac)]:observe(n,off,ga)
 store(0x8013bf78,script+4);call(0x800c02a8);imm(43,2,17,n*stride+24)
 for off,ga in [(28,0x80156488),(32,0x8013bf78),(36,0x8013bf98),(40,0x801564ac),(44,0x80150d08+c['depth']*4),(48,0x8013bd40),(52,state+0x10)]:observe(n,off,ga)
 observe(n,56,0x80150d08+(c['depth']+1)*4)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:]);payload.extend(bytes(entry-load-len(payload)));payload.extend(b''.join(struct.pack('<I',w) for w in words));assert load+len(payload)<blockbase
payload.extend(bytes(blockbase-load-len(payload)));payload.extend(sce[start:end]);payload.extend(bytes((-len(payload))%2048))
header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,0x801ff000,0)
fixture=bytes(header)+payload;a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture);assert fixture[2048:2048+size]==src[2048:]
regions={name:{'address':hex(pc),'length':n,'sha256':hashlib.sha256(src[pc-load+2048:pc-load+2048+n]).hexdigest()} for name,pc,n in [('E8_handler',0x800c02a8,0x3bc),('self_relative_resolver',0x800697bc,0x3c)]}
m=dict(source_sha256=EXE_SHA,scenario_sha256=SCE_SHA,fixture_sha256=hashlib.sha256(fixture).hexdigest(),original_payload_unchanged=True,source_entry_executed=False,actual_scenario_entry_executed=False,entry=hex(entry),done=hex(done),loaded_block64_copy=hex(blockbase),loaded_block_length=end-start,loaded_block_sha256=hashlib.sha256(sce[start:end]).hexdigest(),selected_entry=hex(selected),result_stride=stride,regions=regions,cases=cases)
(a.output/'probe-manifest.json').write_text(json.dumps(m,indent=2)+'\n')
lua=f'return {{done={done},out={out},stride={stride},script={script},selected={selected},blockbase={blockbase},cases={{\n'
for c in cases:lua+='{'+','.join(k+'='+str(v) for k,v in c.items())+'},\n'
(a.output/'probe-cases.lua').write_text(lua+'}}\n');print({'pairs':len(cases),'done':hex(done),'selected':hex(selected)})
