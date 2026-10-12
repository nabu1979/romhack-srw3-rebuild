# SPDX-License-Identifier: MIT
"""Self-authored, fixed-layout MIPS-I callback replacement; no original writes."""
import hashlib, struct
START,END=0x800e97ac,0x800e994c
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
R={v:k for k,v in enumerate(REG)}
def require(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
class Assembler:
 def __init__(self):self.rows=[];self.labels={};self.fixups=[]
 def emit(self,w,asm):self.rows.append({'pc':START+len(self.rows)*4,'word':w,'asm':asm})
 def label(self,n):require(n not in self.labels,'Duplicate label');self.labels[n]=START+len(self.rows)*4
 def imm(self,op,t,s,n,name):self.emit(op<<26|R[s]<<21|R[t]<<16|(n&65535),f'{name} {t},{s},{n}')
 def rr(self,fn,d,s,t,name):self.emit(R[s]<<21|R[t]<<16|R[d]<<11|fn,f'{name} {d},{s},{t}')
 def move(self,d,s):self.rr(33,d,s,'zero','addu')
 def shift(self,fn,d,t,n,name):self.emit(R[t]<<16|R[d]<<11|n<<6|fn,f'{name} {d},{t},{n}')
 def lw(self,t,n,s):self.imm(35,t,s,n,'lw')
 def lh(self,t,n,s):self.imm(33,t,s,n,'lh')
 def lhu(self,t,n,s):self.imm(37,t,s,n,'lhu')
 def sw(self,t,n,s):self.imm(43,t,s,n,'sw')
 def lui(self,t,n):self.imm(15,t,'zero',n,'lui')
 def addiu(self,t,s,n):self.imm(9,t,s,n,'addiu')
 def andi(self,t,s,n):self.imm(12,t,s,n,'andi')
 def branch(self,op,s,t,label):self.fixups.append((len(self.rows),label));self.emit(op<<26|R[s]<<21|R[t]<<16,f'branch{op} {s},{t},{label}')
 def jal(self,target):self.emit(3<<26|(target>>2&0x3ffffff),f'jal {target:#x}')
 def nop(self):self.emit(0,'nop')
 def finish(self):
  for i,l in self.fixups:
   row=self.rows[i];d=(self.labels[l]-row['pc']-4)//4;require(-32768<=d<=32767,'Branch range');row['word']|=d&65535;row['target']=self.labels[l]
  return b''.join(struct.pack('<I',r['word'])for r in self.rows),self.rows,self.labels

def generate():
 a=Assembler()
 a.label('entry')
 a.lw('v0',0x370,'gp');a.lw('a2',0x314,'gp')
 a.addiu('sp','sp',-32);a.sw('ra',24,'sp');a.sw('s1',20,'sp');a.sw('s0',16,'sp');a.sw('s2',28,'sp')
 a.shift(0,'v0','v0',2,'sll');a.rr(33,'v0','v0','a2','addu')
 a.lw('a0',12,'v0');a.lw('v1',20,'v0');a.sw('a0',0,'a2');a.sw('v1',4,'a2')
 a.lw('v0',28,'v0');a.addiu('a1','zero',64);a.sw('v0',8,'a2');a.jal(0x80104fb8);a.addiu('s2','zero',16)
 a.label('update_begin')
 a.lw('a0',0x374,'gp');a.lui('v0',0x8015);a.sw('zero',0xa28,'a0');a.lhu('v0',0x57e4,'v0')
 a.addiu('v1','zero',0x90f);a.andi('v0','v0',0x90f);a.branch(5,'v0','v1','vm_begin');a.lh('v0',0,'a0')
 a.addiu('a0','zero',15);a.jal(0x80069758);a.move('a1','zero');a.branch(4,'zero','zero','epilogue');a.nop()
 a.label('vm_begin');a.move('s0','zero');a.branch(6,'v0','zero','vm_end');a.addiu('s1','zero',4)
 a.rr(33,'v0','a0','s1','addu');a.label('vm_loop');a.sw('v0',0x368,'gp');a.jal(0x800ea350);a.addiu('s0','s0',1);a.lw('a0',0x374,'gp');a.addiu('s1','s1',16);a.lh('v0',0,'a0');a.nop();a.rr(42,'v0','s0','v0','slt');a.branch(5,'v0','zero','vm_loop');a.rr(33,'v0','a0','s1','addu')
 a.label('vm_end');a.jal(0x800e9d2c);a.nop();a.jal(0x800e9ad0);a.nop();a.jal(0x800e9e4c);a.nop()
 a.label('update_end')
 a.lw('v1',0x374,'gp');a.lui('t0',0x8015);a.lw('v0',0xa28,'v1');a.lhu('t1',0x57e4,'t0')
 a.rr(38,'t2','s0','s2','xor');a.rr(37,'v0','v0','t2','or');a.lhu('t0',0x57e2,'t0');a.branch(5,'v0','zero','post');a.andi('t1','t1',0x828)
 # t1 now holds only R1 and skip bits; OR pressed skip then demand exactly R1.
 a.andi('t0','t0',0x820);a.rr(37,'t0','t0','t1','or');a.addiu('t1','zero',8);a.branch(5,'t0','t1','post');a.lui('t0',0x8017)
 a.lw('t1',0xf4,'v1');a.addiu('t0','t0',-0x46d8);a.branch(4,'t0','t1','update_begin');a.addiu('s2','zero',-1)
 a.label('post');a.lh('t0',0xa24,'v1');a.lw('v0',0x370,'gp');a.branch(4,'t0','zero','render');a.shift(0,'v0','v0',2,'sll')
 a.rr(33,'v0','v0','v1','addu');a.lw('s1',0xa38,'v0');a.lui('s0',0x1414);a.imm(13,'s0','s0',0xc0c,'ori')
 a.label('palette_loop');a.lw('v0',0x314,'gp');a.move('a1','s1');a.lw('v0',0,'v0');a.andi('a0','s0',255);a.jal(0x80109750);a.rr(33,'a0','v0','a0','addu');a.shift(2,'s0','s0',8,'srl');a.branch(5,'s0','zero','palette_loop');a.addiu('s1','s1',24)
 a.label('render');a.lw('a0',0x314,'gp');a.jal(0x800ee234);a.nop();a.lui('a0',0x8015);a.addiu('a0','a0',0x5810);a.lw('v0',0x370,'gp');a.lw('v1',0x314,'gp');a.shift(0,'v0','v0',10,'sll');a.lw('a2',0,'v1');a.rr(33,'a0','v0','a0','addu');a.jal(0x80109790);a.addiu('a1','a2',252)
 a.label('epilogue');a.lw('ra',24,'sp');a.lw('s1',20,'sp');a.lw('s0',16,'sp');a.lw('s2',28,'sp');a.emit(R['ra']<<21|8,'jr ra');a.addiu('sp','sp',32)
 return a.finish()
if __name__=='__main__':
 b,rs,ls=generate();print(len(b),END-START,ls)
 for r in rs:print(f"{r['pc']:08x} {r['word']:08x} {r['asm']}")
