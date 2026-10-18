#!/usr/bin/env python3
"""Read-only finite source arithmetic check on synthetic values; no game run.
Original instructions are read privately from the hash-pinned BOOT, never emitted.
"""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parents[2]
BOOT=ROOT/'private/project/disc/SLPS_025.30'
PIN='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
def require(v,s):
 if not v:raise ValueError(s)
def source_bytes(b,addr,n):
 off=addr-0x80010000+0x800;require(0x800<=off<=len(b)-n,'source bound');return b[off:off+n]
def signed(v):return v-0x100000000 if v&0x80000000 else v
def execute_arithmetic(code,color,amount):
 # Independent bounded MIPS arithmetic evaluator. No data-memory operations,
 # hardware, callbacks, guest process, trace, address log, or instruction output.
 regs=[0]*32;regs[4]=color;regs[5]=amount;regs[31]=0xfffffffc
 pc=0;pending=None
 for _ in range(100):
  if pc==0xfffffffc:return regs[2]
  require(pc%4==0 and pc//4<len(code),'arithmetic control extent')
  word=code[pc//4];op=word>>26;rs=(word>>21)&31;rt=(word>>16)&31;rd=(word>>11)&31;sh=(word>>6)&31;fn=word&63;imm=word&65535
  old=pending;pending=None
  if op==0:
   if fn==0:regs[rd]=regs[rt]<<sh
   elif fn==3:regs[rd]=signed(regs[rt])>>sh
   elif fn==8:pending=regs[rs]
   elif fn==33:regs[rd]=regs[rs]+regs[rt]
   elif fn==35:regs[rd]=regs[rs]-regs[rt]
   elif fn==36:regs[rd]=regs[rs]&regs[rt]
   elif fn==37:regs[rd]=regs[rs]|regs[rt]
   elif fn==43:regs[rd]=int(regs[rs]<regs[rt])
   else:raise ValueError('outside arithmetic instruction set')
  elif op==12:regs[rt]=regs[rs]&imm
  elif op in (4,5):
   off=imm-65536 if imm&32768 else imm
   take=(regs[rs]==regs[rt])==(op==4);pending=pc+4+4*off if take else pc+8
  elif op==2:
   # Actual absolute jumps must resolve inside this exact pure function.
   pending=((word&0x3ffffff)<<2|0x80000000)-0x8005fb8c
  else:raise ValueError('nonarithmetic instruction forbidden')
  require(old is None or pending is None,'branch in delay slot forbidden')
  regs=[v&0xffffffff for v in regs];regs[0]=0;pc=old if old is not None else pc+4
 raise ValueError('arithmetic did not return')
def levels(start,step):
 require(0<step<256 and 0<start<=65535,'positive source type bounds');out=[];cur=start
 while cur>step:cur-=step;out.append(cur)
 return out

def main():
 b=BOOT.read_bytes();require(hashlib.sha256(b).hexdigest()==PIN,'BOOT identity')
 carrier=source_bytes(b,0x8013be70,400)
 # Derive the initializer from the actual copied carrier instruction. Do not
 # seed either the reference sequence or a preferred candidate by hand.
 w=struct.unpack_from('<I',carrier,0x18)[0]
 require(w>>26==9 and (w>>21)&31==0 and (w>>16)&31==19,'original signed-add immediate initializer')
 initial=w&65535;require(initial<32768,'positive initializer')
 op=source_bytes(b,0x80013868,3);require(op[:2]==bytes([0x70,0x46]),'original fixed command identity');step=op[2]
 reference=levels(initial,step);require(bool(reference),'original positive palette stage')
 # Search the legal unsigned-byte domain independently; no expected candidate
 # number is used as an assertion or returned as an implementation decision.
 candidates=[{'step':s,'positive_passes':len(levels(initial,s)),'last_positive':levels(initial,s)[-1]} for s in range(1,256) if levels(initial,s) and levels(initial,s)[-1]==reference[-1]]
 codebytes=source_bytes(b,0x8005fb8c,0x84);code=struct.unpack('<33I',codebytes)
 checks=0
 for amount in sorted(set([initial,reference[-1]])):
  delta=(amount>>3)&63
  for color in range(65536):
   predicted=sum(max(0,((color>>shift)&31)-delta)<<shift for shift in (0,5,10))
   require(execute_arithmetic(code,color,amount)==predicted,'original arithmetic mismatch');checks+=1
 result={'schema':'srw-postrestore-fade-source-model-v1','source_boot_sha256':PIN,'carrier_sha256':hashlib.sha256(carrier).hexdigest(),'arithmetic_sha256':hashlib.sha256(codebytes).hexdigest(),'initializer_derived_from_instruction':initial,'original_step_derived_from_script':step,'original_positive_passes':len(reference),'original_last_positive':reference[-1],'matching_byte_candidates':candidates,'synthetic_arithmetic_checks':checks,'source_arithmetic_verified':True,'guest_execution':False,'new_guest_logging':False,'runtime_changed':False,'ready_for_runtime':False,'remaining_obligations':['source/destination palette writers across removed frame opportunities','fixed site/VM owner and same timeline binding','normal phase0/1 and resource/callback processing preserved','callsite copied-code and palette identities; no saved-state substitution']}
 out=Path(__file__).parent/'source-model-validation.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
