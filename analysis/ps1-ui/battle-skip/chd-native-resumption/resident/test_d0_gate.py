from d0_gate import emit,STATE_BYTES,m
import struct,json

def trial(base,state,phase,depth,original,changed=None):
 code,_=emit(base,state);words=struct.unpack('<'+'I'*(len(code)//4),code)
 regs=[(i*0x10201)&0xffffffff for i in range(32)];regs[0]=0;regs[2]=original;regs[29]=0x81110000;before=regs[:]
 mem={state:phase,state+4:depth,0x8013bf78:0x80011e52,0x8013bf98:depth}
 for i in range(6):mem[state+8+i*4]=mem[0x80150d08+i*4]=0x80011000+4*i
 if changed:mem.update(changed)
 initial=mem.copy();pc=base;pending=None;stores=[]
 for step in range(512):
  if pc in [0x800b9f04,0x800b9f14]:break
  assert base<=pc<base+len(code)
  w=words[(pc-base)//4];op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;imm=w&65535;si=imm if imm<32768 else imm-65536
  next_target=None
  if w==0:pass
  elif op==9:regs[rt]=(regs[rs]+si)&0xffffffff
  elif op==15:regs[rt]=imm<<16
  elif op==13:regs[rt]=regs[rs]|imm
  elif op==35:
   # Emitted load delay must be explicitly safe, not hidden by this model.
   assert words[(pc-base)//4+1]==0;regs[rt]=mem[(regs[rs]+si)&0xffffffff]
  elif op==43:
   addr=(regs[rs]+si)&0xffffffff;mem[addr]=regs[rt];stores.append(addr)
  elif op in [4,5]:
   take=(regs[rs]==regs[rt]) if op==4 else (regs[rs]!=regs[rt]);next_target=pc+4+4*si if take else pc+8
  elif op==2:next_target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
  else:raise AssertionError(hex(w))
  assert regs[0]==0
  if pending is not None:
   assert next_target is None;pc=pending;pending=None
  else:pc+=4;pending=next_target
 else:raise AssertionError('bounded return')
 assert regs==before
 assert set(stores)<={state,before[29]-16,before[29]-12,before[29]-8}
 assert all(mem[k]==v for k,v in initial.items() if k!=state)
 return pc,mem[state],len(code)
count=0
for base,state in [(0x81000000,0x81010000),(0x8200fff0,0x82108000)]:
 for d in [1,6]:
  for v in [0,0x40]:
   dest,phase,size=trial(base,state,1,d,v);assert dest==0x800b9f04 and phase==2;count+=1
   for phase in [0,2,3]:
    dest,p,_=trial(base,state,phase,d,v);assert dest==(0x800b9f04 if v else 0x800b9f14) and p==phase;count+=1
   for change in [{0x8013bf78:0x80011e54},{0x8013bf98:2},{0x80150d08:0}]:
    dest,p,_=trial(base,state,1,d,v,change);assert dest==(0x800b9f04 if v else 0x800b9f14) and p==0;count+=1
 for i in range(6):
  dest,p,_=trial(base,state,1,6,0,{0x80150d08+4*i:0});assert dest==0x800b9f14 and p==0;count+=1
print(json.dumps({'checks':count,'emitted_code_bytes':size,'state_bytes':STATE_BYTES,'subtotal':size+STATE_BYTES,'remaining_of_928':928-size-STATE_BYTES,'runtime_ready':False,'binary_written':False}))
