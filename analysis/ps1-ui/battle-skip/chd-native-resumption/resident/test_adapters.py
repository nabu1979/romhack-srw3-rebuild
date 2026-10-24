"""Bounded emitted-instruction model. This is NOT an emulator/gameplay test."""
import struct,json
import input_pair,commit_wrapper,dispatch_receipt
R=input_pair.m.R
BASE,STATE,BANK,SP,RET=0x81000000,0x81010000,0x82000000,0x81110000,0x80069af4
class Memory(dict):
 def put(self,a,v,n=4):
  for i in range(n):self[a+i]=(v>>(8*i))&255
 def getv(self,a,n=4):return sum(self.get(a+i,0)<<(8*i) for i in range(n))
def run(code,entry,mem,regs,stops,external=None):
 words=struct.unpack('<'+'I'*(len(code)//4),code);pc=entry;pending=None;calls=[];writes=[]
 for step in range(5000):
  if pc in stops:return pc,regs,mem,calls,writes
  if external and pc in external:
   calls.append(pc);external[pc](regs,mem);pc=regs[31];continue
  assert BASE<=pc<BASE+len(code),(hex(pc),len(code))
  w=words[(pc-BASE)//4];op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;im=w&65535;si=im if im<32768 else im-65536;fn=w&63;nxt=None
  if w==0:pass
  elif op in (2,3):
   nxt=(pc+4)&0xf0000000|(w&0x3ffffff)<<2
   if op==3:regs[31]=pc+8
  elif op in (4,5):nxt=pc+4+4*si if ((regs[rs]==regs[rt])==(op==4)) else pc+8
  elif op==9:regs[rt]=(regs[rs]+si)&0xffffffff
  elif op==15:regs[rt]=im<<16
  elif op==13:regs[rt]=regs[rs]|im
  elif op==14:regs[rt]=regs[rs]^im
  elif op==12:regs[rt]=regs[rs]&im
  elif op in (35,36,37):regs[rt]=mem.getv((regs[rs]+si)&0xffffffff,{35:4,36:1,37:2}[op])
  elif op==43:
   address=(regs[rs]+si)&0xffffffff;mem.put(address,regs[rt]);writes.append(address)
  elif op==0 and fn in (8,9):
   nxt=regs[rs]
   if fn==9:regs[rd]=pc+8
  elif op==0 and fn==0:regs[rd]=(regs[rt]<<(w>>6&31))&0xffffffff
  elif op==0 and fn in (33,37,38):regs[rd]=({33:lambda:(regs[rs]+regs[rt])&0xffffffff,37:lambda:regs[rs]|regs[rt],38:lambda:regs[rs]^regs[rt]}[fn])()
  else:raise AssertionError(hex(w))
  regs[0]=0
  if pending is not None:assert nxt is None;pc=pending;pending=None
  else:pc+=4;pending=nxt
 raise AssertionError('bounded instruction count')
def fixture(kind):
 m=Memory();g=[i*0x10201 for i in range(32)];g[0]=0;g[29]=SP;g[31]=RET
 d=1 if kind=='player' else 6;m.put(STATE,0);m.put(0x8013bf98,d);m.put(0x8013bf78,0x80011dcb if d==1 else 0x80011d56)
 for i in range(d):m.put(0x80150d08+4*i,0x80011375 if d==1 else (0x800173b1 if i==5 else 0x80011000+i*4))
 m.put(0x8013c12c,10 if d==1 else 11,1)
 for i in range(16):m.put(0x80156010+2*i,65535^(1<<i),2)
 g[4]=g[5]=g[2]=g[19]=0
 return m,g
def banks(m,held):
 for p in [0x801557e2,0x801557f2]:
  m.put(p,held,2);m.put(p+2,held,2);m.put(p+4,0,2)
checks=0
code,_,labels=input_pair.emit(BASE,STATE)
for kind in ['player','enemy']:
 for caller in ([0x80011375,0x8001128d] if kind=='player' else [0x800173b1]):
  m,g=fixture(kind);m.put(0x80150d08+(0 if kind=='player' else 20),caller);banks(m,0)
  end=0x8006b6bc if kind=='player' else 0x8006a7b0
  run(code,labels[kind],m,g,{end});assert m.getv(STATE)==7;checks+=1
  banks(m,0x80);g[4]=g[19]=0x80;g[5]=g[2]=0;before=g[:]
  _,g,m,_,wr=run(code,labels[kind],m,g,{end});assert m.getv(STATE)==(3 if kind=='player' else 4);checks+=1
  assert (g[4] if kind=='player' else g[16])==0xa0;checks+=1
  assert g[29]==SP and all(g[i]==before[i] for i in [8,9,10,11,12,31]);checks+=1
  assert all(STATE<=p<STATE+32 or SP-24<=p<SP for p in wr);checks+=1
 for fault in ['held_without_release','wrong_caller','wrong_menu','mapped_combo','wrong_bank','changed_prefix']:
  m,g=fixture(kind);banks(m,0);run(code,labels[kind],m,g,{end});banks(m,0x80);g[4]=g[19]=0x80;g[2]=g[5]=0
  if fault=='held_without_release':m.put(STATE,0)
  if fault=='wrong_caller':m.put(0x80150d08+(0 if kind=='player' else 20),0)
  if fault=='wrong_menu':m.put(0x8013c12c,3,1)
  if fault=='mapped_combo':m.put(0x801557f2,0xa0,2);g[19]=0xa0
  if fault=='wrong_bank':m.put(0x801557f2,0,2);g[19]=0
  if fault=='changed_prefix':m.put(STATE+8,0)
  run(code,labels[kind],m,g,{end});assert m.getv(STATE)==0;checks+=1
# Original remapping is honored: raw buttons/map may differ, logical Square is
# consumed exactly as the original native handlers consume their mapped bank.
for kind in ['player','enemy']:
 m,g=fixture(kind);banks(m,0);end=0x8006b6bc if kind=='player' else 0x8006a7b0;run(code,labels[kind],m,g,{end})
 banks(m,0x80);m.put(0x801557e2,0x20,2);m.put(0x801557e4,0x20,2);m.put(0x80156010,0,2);g[4]=g[19]=0x80;g[2]=g[5]=0
 run(code,labels[kind],m,g,{end});assert m.getv(STATE)==(3 if kind=='player' else 4);checks+=1
# Original dispatch result is preserved and one original call occurs.
code,_=dispatch_receipt.emit(BASE,STATE,BANK)
for phase,operand,target,value,nextphase in [(3,0x80011dcb,0x8006b608,0x5003,6),(4,0x80011d56,0x8006a5cc,0x5002,5),(5,0x80011d5f,0x8006a5cc,0x5001,6),(6,0x80011e50,0x800934f4,0x6001,1)]:
 for wrong in [False,True]:
  m,g=fixture('player');m.put(STATE,phase);m.put(STATE+4,1);m.put(STATE+8,m.getv(0x80150d08));m.put(0x8013bf78,operand);g[2]=target
  val=value if not wrong else 99
  def handler(reg,mem):reg[2]=val
  _,g,m,calls,_=run(code,BASE,m,g,{RET},{target:handler});assert calls==[target] and g[2]==val and m.getv(STATE)==(0 if wrong else nextphase);checks+=1
code,_=commit_wrapper.emit(BASE,STATE,BANK)
for status in [0,1,2,3,99]:
 m,g=fixture('player');m.put(STATE,2);m.put(STATE+4,1);m.put(STATE+8,m.getv(0x80150d08));m.put(0x80150d0c,0x80011e8a);m.put(0x8013bf98,2);m.put(0x8013bf78,0x80011eef);before=g[:]
 def step(reg,mem):reg[2]=status
 pc,g,m,calls,_=run(code,BASE,m,g,{RET,commit_wrapper.ORIGINAL},{BANK:step})
 assert calls==[BANK] and pc==(commit_wrapper.ORIGINAL if status in (1,2) else RET);assert m.getv(STATE)==(0 if status in (1,2) else 2);assert g[29]==SP and g[31]==RET and g[4:8]==before[4:8];checks+=1
 if status not in (1,2):assert g[2]==0
# Unrelated opcode runs with original SP, RA and arguments, not our frame.
code,_=dispatch_receipt.emit(BASE,STATE,BANK)
m,g=fixture('player');m.put(0x8013bf78,0x80012000);g[2]=0x80070100;before=g[:]
pc,g,m,calls,_=run(code,BASE,m,g,{0x80070100});assert g==before and not calls;checks+=1
# Admission failure keeps original D0 result and clears request; success leaves
# original D0 dispatcher to reach the separate owned branch gate.
code,_=dispatch_receipt.emit(BASE,STATE,BANK)
for admit in [0,1,2]:
 m,g=fixture('player');m.put(STATE,1);m.put(STATE+4,1);m.put(STATE+8,m.getv(0x80150d08));m.put(0x8013bf78,0x80011e52);g[2]=0x800b9e28
 def prepare(reg,mem):reg[2]=admit;reg[4]=0xdead
 def original(reg,mem):reg[2]=0x6003
 _,g,m,calls,_=run(code,BASE,m,g,{RET},{BANK:prepare,0x800b9e28:original})
 assert calls==[BANK,0x800b9e28] and g[2]==0x6003 and m.getv(STATE)==(1 if admit==1 else 0);checks+=1
import d0_gate_compact
code,_=d0_gate_compact.emit(BASE,STATE)
for depth in [1,6]:
 for phase in [0,1,2,7]:
  for flag in [0,0x40]:
   m,g=fixture('player' if depth==1 else 'enemy');m.put(STATE,phase);m.put(STATE+4,depth);m.put(0x8013bf78,0x80011e52)
   for i in range(depth):m.put(STATE+8+4*i,m.getv(0x80150d08+4*i))
   g[2]=flag;before=g[:];pc,g,m,_,_=run(code,BASE,m,g,{0x800b9f04,0x800b9f14})
   assert g==before and pc==(0x800b9f04 if phase==1 or flag else 0x800b9f14) and m.getv(STATE)==(2 if phase==1 else phase);checks+=1
import root_reset
root_code,_=root_reset.emit(BASE,STATE)
for phase in range(8):
 m,g=fixture('player');m.put(STATE,phase);before=g[:]
 _,g,m,_,wr=run(root_code,BASE,m,g,{0x80069858});assert m.getv(STATE)==0 and all(g[i]==before[i] for i in range(32) if i!=2);assert set(wr)<={STATE,SP-8};checks+=1
import ingress
entries={k:BANK+i*4096 for i,k in enumerate(ingress.KINDS)}
ingress_code,_,entrypoints=ingress.emit(BASE,STATE,entries)
for kind in ingress.KINDS:
 for valid in [0,1,2]:
  m,g=fixture('player');m.put(STATE,valid);g[2]=0x80070100 if kind=='dispatch' else 0;g[19]=0;before=g[:]
  fallback={'dispatch':0x80070100,'player':0x8006b6bc,'enemy':0x8006a7b0,'d0':0x800b9f14,'commit':0x800957a8,'root':0x80069858}[kind]
  pc,g,m,_,wr=run(ingress_code,entrypoints[kind],m,g,{fallback,entries[kind]})
  assert pc==(entries[kind] if valid==1 else fallback);assert all(g[i]==before[i] for i in [8,9,10,29,31]);assert all(SP-16<=p<SP for p in wr);checks+=1
print(json.dumps({'emitted_instruction_checks':checks,'game_executed':False,'media_written':False,'shared_input_bytes':len(input_pair.emit(BASE,STATE)[0]),'dispatch_receipt_bytes':len(dispatch_receipt.emit(BASE,STATE,BANK)[0]),'commit_wrapper_bytes':len(commit_wrapper.emit(BASE,STATE,BANK)[0]),'compact_d0_bytes':len(code),'root_reset_bytes':len(root_code),'optional_ingress_bytes':len(ingress_code)}))
