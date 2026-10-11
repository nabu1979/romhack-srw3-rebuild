# SPDX-License-Identifier: MIT
"""Private original-byte policy branch slices with explicit boundary returns.

Copies 80093F0C..F30 and 80094034..7C byte-for-byte to new addresses.
All relative branches retain their displacement. Own return markers stand at
out-of-scope weapon/defend-evade exits; no full helper or AI routine is executed.
"""
import argparse,hashlib,json,pathlib,struct
p=argparse.ArgumentParser();p.add_argument('source_exe',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
src=a.source_exe.read_bytes();sha=hashlib.sha256(src).hexdigest();assert sha=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
load,size=struct.unpack_from('<II',src,0x18);assert load==0x80010000 and len(src)==size+2048
entry=0x80160000;robot=0x801d0000;pilot=robot+0x100;out=0x801e0000;stack=0x801ff000
slices=[dict(name='mode1_post_damage',source=0x80093f0c,length=0x28,address=0x80168000,choice=0x28,weapon=0x4c),dict(name='mode2_post_damage_or_level',source=0x80094034,length=0x4c,address=0x80168100,choice=0x4c,weapon=0x74)]
cases=[]
for mode,hit in ((1,1),(2,1),(2,0)):
 for gate in (0,1):
  for damage in (99,100,101):
   for al,dl in ((10,9),(10,10),(10,11)):
    for maxhp in (100,1000):
     choice=(hit and damage>=100 and gate) or (mode==2 and al<dl)
     cases.append(dict(mode=mode,hit_nonzero=hit,damage=damage,hp=100,max_hp=maxhp,attacker_level=al,defender_level=dl,special_gate=gate,expected=int(bool(choice))))
words=[]
def emit(w):words.append(w)
def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
def addr(r,v):imm(15,r,0,v>>16);imm(13,r,r,v&65535)
def li(r,v):imm(13,r,0,v)
def nop():emit(0)
emit(0x40806000);nop();nop();addr(19,robot);addr(20,out);addr(21,pilot);addr(28,0x8013bcf0);addr(29,stack-512)
addr(8,0xa55aa55a)
for base in (19,21):
 for off in range(0,64,4):imm(43,8,base,off)
addr(9,0x8013bd2c);imm(43,19,9,0);imm(43,21,9,4)
for i,c in enumerate(cases):
 for value,base,offset,op in ((c['hp'],19,0x16,41),(c['max_hp'],19,0x1a,41),(c['defender_level'],21,2,40),(c['attacker_level'],29,0x1c2,40)):
  li(8,value);imm(op,8,base,offset)
 li(16,c['special_gate']);li(2,c['damage'])
 target=slices[0]['address'] if c['mode']==1 else slices[1]['address']+(0x28 if not c['hit_nonzero'] else 0)
 emit(3<<26|(target>>2&0x3ffffff));nop()
 imm(43,2,20,i*20)
 for result_offset,base,offset,op in ((4,19,0x16,37),(8,19,0x1a,37),(12,21,2,36),(16,29,0x1c2,36)):
  imm(op,8,base,offset);nop();imm(43,8,20,i*20+result_offset)
done=entry+len(words)*4;emit(2<<26|(done>>2&0x3ffffff));nop()
payload=bytearray(src[2048:])
def put(address,data):
 off=address-load
 if len(payload)<off+len(data):payload.extend(bytes(off+len(data)-len(payload)))
 payload[off:off+len(data)]=data
put(entry,b''.join(struct.pack('<I',w) for w in words))
assert entry+len(words)*4<slices[0]['address']
for item in slices:
 code=src[item['source']-load+2048:item['source']-load+2048+item['length']]
 put(item['address'],code)
 for offset,result in ((item['choice'],1),(item['weapon'],0)):
  put(item['address']+offset,struct.pack('<III',0x34020000|result,0x03e00008,0))
 assert payload[item['address']-load:item['address']-load+item['length']]==code
 item['sha256']=hashlib.sha256(code).hexdigest()
 item['copy_byte_identical']=True;item['conditional_branches']=[]
 for offset in range(0,len(code),4):
  word=struct.unpack_from('<I',code,offset)[0];op=word>>26
  # These exact slices have only loads, integer compares/shifts, LUI, NOP,
  # and BEQ/BNE. No absolute code transfer or PC capture is relocated.
  assert op in (0,4,5,15,35,36,37)
  if op==0:assert word&63 in (0,43)
  if op in (4,5):
   disp=word&65535;disp=disp-65536 if disp&32768 else disp
   source_target=item['source']+offset+4+disp*4
   mapped_target=item['address']+offset+4+disp*4
   relative=source_target-item['source']
   assert 0<=relative<item['length'] or relative in (item['choice'],item['weapon'])
   assert mapped_target==item['address']+relative
   item['conditional_branches'].append(dict(source_pc=hex(item['source']+offset),source_target=hex(source_target),mapped_pc=hex(item['address']+offset),mapped_target=hex(mapped_target),target_kind='inside_original_slice' if relative<item['length'] else 'own_boundary_return'))
payload.extend(bytes((-len(payload))%2048));header=bytearray(2048);header[:8]=b'PS-X EXE';struct.pack_into('<IIII',header,0x10,entry,0x8013bcf0,load,len(payload));struct.pack_into('<II',header,0x30,stack,0)
fixture=bytes(header)+payload;a.output.mkdir(parents=True,exist_ok=True);(a.output/'probe.exe').write_bytes(fixture)
manifest=dict(source_sha256=sha,fixture_sha256=hashlib.sha256(fixture).hexdigest(),original_payload_unchanged=fixture[2048:2048+size]==src[2048:],original_entry_executed=False,entry=hex(entry),done=hex(done),slices=slices,boundary_returns='Own 1=choice-call edge,0=weapon-call edge; neither callee runs',hit_zero_model='Mode2 enters existing level-only edge; mode1 hit-zero edge is static-only',cases=cases)
(a.output/'probe-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
lua=f'return {{done={done},out={out},robot={robot},pilot={pilot},cases={{\n'
for c in cases:lua+='{'+','.join(k+'='+str(v) for k,v in c.items())+'},\n'
(a.output/'probe-cases.lua').write_text(lua+'}}\n');print(json.dumps({'cases':len(cases),'done':hex(done),'original_payload_unchanged':manifest['original_payload_unchanged']}))
