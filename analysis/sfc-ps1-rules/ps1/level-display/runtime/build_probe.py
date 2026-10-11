# SPDX-License-Identifier: MIT
"""Private pilot-level display fixture. Original UI load slice + original formatter."""
import argparse,hashlib,json,pathlib,struct
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sha=hashlib.sha256(src).hexdigest();assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
entry=0x80160000;adapter=0x80168000;pilot=0x801d0000;out=0x801e0000;ring=0x8013c188;stride=32
levels=[0,1,2,9,10,49,50,98,99,100,254,255]
read=lambda a,n:src[a-load+2048:a-load+2048+n]
code=read(0x800992d8,24);assert code==read(0x80099fc4,24)
expected=[0x3c028014,0x8c42bd30,0x00002021,0x90460002,0x0c01c710,0x00802821]
assert list(struct.unpack('<6I',code))==expected
# Six source words are byte-identical between two UI callers. Their one JAL
# still targets original 80071C40 because source/copy are both in segment 8.
copy=adapter+4;jalpc=copy+16;assert ((jalpc+4)&0xf0000000)|((expected[4]&0x3ffffff)<<2)==0x80071c40
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def nop():emit(0)
def store(a,v):addr(8,a);addr(9,v);imm(43,9,8,0)
emit(0x40806000);nop();nop();addr(16,pilot);addr(17,out);addr(18,ring);addr(28,0x8013bcf0)
store(0x8013bd30,pilot)
for n,level in enumerate(levels):
 addr(8,0xa5a5a5a5)
 for off in range(0,16,4):imm(43,8,16,off)
 for off in range(-4,20,4):imm(43,8,18,off)
 imm(13,8,0,level);imm(40,8,16,2)
 store(0x8013bed4,ring-1) # gp+1E4 output cursor, increments before each write.
 emit(3<<26|(adapter>>2&0x3ffffff));nop()
 for off in range(0,16,4):imm(35,8,18,off);nop();imm(43,8,17,n*stride+off)
 addr(9,0x8013bed4);imm(35,8,9,0);nop();imm(43,8,17,n*stride+16)
 imm(35,8,16,0);nop();imm(43,8,17,n*stride+20)
 imm(35,8,18,-4);nop();imm(43,8,17,n*stride+24)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:])
def put(a,b):
 off=a-load
 if len(payload)<off+len(b):payload.extend(bytes(off+len(b)-len(payload)))
 payload[off:off+len(b)]=b
put(entry,b''.join(struct.pack('<I',w) for w in words));assert entry+len(words)*4<adapter
# Own save/return adapter surrounds original words. Formatter preserves s7.
put(adapter,struct.pack('<I',0x03e0b821)+code+struct.pack('<II',0x02e00008,0))
assert payload[copy-load:copy-load+24]==code
payload.extend(bytes((-len(payload))%2048));header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,0x801ff000,0)
fixture=bytes(header)+payload;assert fixture[2048:2048+size]==src[2048:]
a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture)
regions={name:dict(address=hex(pc),length=n,sha256=hashlib.sha256(read(pc,n)).hexdigest()) for name,pc,n in [('number_wrapper',0x80071c40,0x1c8),('decimal_formatter',0x8010a820,0x884),('digit_mapper',0x80072ddc,0x100),('UI_ring_writer',0x80072acc,0x310)]}
m=dict(source_sha256=sha,fixture_sha256=hashlib.sha256(fixture).hexdigest(),original_payload_unchanged=True,retail_entry_executed=False,whole_UI_executed=False,entry=hex(entry),done=hex(done),levels=levels,ring_base=hex(ring),slice=dict(source='0x800992d8',second_identical_source='0x80099fc4',length=24,copied_address=hex(copy),copy_byte_identical=True,sha256=hashlib.sha256(code).hexdigest(),JAL_original_target='0x80071c40',JAL_copied_target='0x80071c40',adapter='Own move s7,ra before slice; jr s7/nop after slice; original JAL return stays within copied slice'),regions=regions)
(a.output/'probe-manifest.json').write_text(json.dumps(m,indent=2)+'\n')
(a.output/'probe-cases.lua').write_text(f'return {{done={done},out={out},stride={stride},ring={ring},levels={{'+','.join(str(x) for x in levels)+'}}\n')
print({'cases':len(levels),'done':hex(done)})
