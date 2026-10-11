# SPDX-License-Identifier: MIT
"""Small read-only MIPS-I word decoder for auditable local PS-X EXE inspection.
It decodes individual words only; it does not prove reachability or emulate hazards.
"""
import argparse, struct
from pathlib import Path
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
def signed(v):return v-65536 if v&32768 else v
def decode(w,pc):
 op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;sa=(w>>6)&31;fn=w&63;im=w&65535;s=signed(im);R=REG
 if not w:return 'nop'
 if op==0:
  if fn in [0,2,3]: return f"{ {0:'sll',2:'srl',3:'sra'}[fn]} {R[rd]}, {R[rt]}, {sa}"
  if fn in [4,6,7]: return f"{ {4:'sllv',6:'srlv',7:'srav'}[fn]} {R[rd]}, {R[rt]}, {R[rs]}"
  if fn==8:return f'jr {R[rs]}'
  if fn==9:return f'jalr {R[rd]}, {R[rs]}'
  if fn in [16,18]:return f"{ {16:'mfhi',18:'mflo'}[fn]} {R[rd]}"
  if fn in [17,19]:return f"{ {17:'mthi',19:'mtlo'}[fn]} {R[rs]}"
  if fn in [24,25,26,27]:return f"{ {24:'mult',25:'multu',26:'div',27:'divu'}[fn]} {R[rs]}, {R[rt]}"
  if fn in [32,33,34,35,36,37,38,39,42,43]:return f"{ {32:'add',33:'addu',34:'sub',35:'subu',36:'and',37:'or',38:'xor',39:'nor',42:'slt',43:'sltu'}[fn]} {R[rd]}, {R[rs]}, {R[rt]}"
  if fn in [12,13]: return f"{ {12:'syscall',13:'break'}[fn]} {(w>>6)&0xfffff}"
 if op in [2,3]:return f"{ {2:'j',3:'jal'}[op]} 0x{((pc+4)&0xf0000000)|((w&0x3ffffff)<<2):08x}"
 if op==1:return f"{ {0:'bltz',1:'bgez',16:'bltzal',17:'bgezal'}.get(rt,'regimm?')} {R[rs]}, 0x{pc+4+s*4:08x}"
 if op in [4,5,6,7]:return f"{ {4:'beq',5:'bne',6:'blez',7:'bgtz'}[op]} {R[rs]}, {R[rt]}, 0x{pc+4+s*4:08x}"
 if op==15:return f'lui {R[rt]}, 0x{im:04x}'
 if op in [8,9,10,11,12,13,14]:return f"{ {8:'addi',9:'addiu',10:'slti',11:'sltiu',12:'andi',13:'ori',14:'xori'}[op]} {R[rt]}, {R[rs]}, {s if op<12 else hex(im)}"
 if op in [32,33,34,35,36,37,38,40,41,42,43,46]:return f"{ {32:'lb',33:'lh',34:'lwl',35:'lw',36:'lbu',37:'lhu',38:'lwr',40:'sb',41:'sh',42:'swl',43:'sw',46:'swr'}[op]} {R[rt]}, {s}({R[rs]})"
 return f'.word 0x{w:08x}'
def load(path):
 b=Path(path).read_bytes()
 if b[:8]!=b'PS-X EXE':raise ValueError('PS-X EXE required')
 base,n=struct.unpack_from('<II',b,0x18)
 if len(b)<0x800+n:raise ValueError('Truncated payload')
 return b,base
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exe');p.add_argument('start',type=lambda x:int(x,0));p.add_argument('end',type=lambda x:int(x,0));a=p.parse_args();b,base=load(a.exe)
 for pc in range(a.start,a.end,4):
  o=pc-base+0x800;w=struct.unpack_from('<I',b,o)[0];print(f'{pc:08x} {w:08x} {decode(w,pc)}')
