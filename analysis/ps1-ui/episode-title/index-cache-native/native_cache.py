# SPDX-License-Identifier: MIT
"""Self-authored bounded MIPS-I cache; no original game bytes or media output."""
import struct
ARENA=0x8015D974; HELPER=ARENA+64; CARRIER=0x8013C000
MAGIC=0x43495831; CANARY=0x5AC3A53C; ORIGIN=0x00561847
LENGTH=3008393; LBA=212756; FIRSTCOUNT=179+3*65536; BIAS=0x8015D400
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split();R={x:i for i,x in enumerate(REG)}
def need(x,s):
 if not x:raise ValueError(s)
class Assembler:
 def __init__(self,base):self.base=base;self.rows=[];self.labels={};self.fix=[];self.policy=[]
 def label(self,s):need(s not in self.labels,'Unique label');self.labels[s]=self.base+4*len(self.rows)
 def emit(self,w,s):self.rows.append({'pc':self.base+4*len(self.rows),'word':w,'asm':s})
 def i(self,op,t,s,n,name):self.emit(op<<26|R[s]<<21|R[t]<<16|(n&65535),f'{name} {t},{s},{n}')
 def rr(self,fn,d,s,t,name):self.emit(R[s]<<21|R[t]<<16|R[d]<<11|fn,f'{name} {d},{s},{t}')
 def shift(self,fn,d,t,n,name):self.emit(R[t]<<16|R[d]<<11|n<<6|fn,f'{name} {d},{t},{n}')
 def li(self,t,n):
  if -32768<=n<=32767:self.i(9,t,'zero',n,'addiu')
  else:self.i(15,t,'zero',n>>16,'lui');self.i(13,t,t,n&65535,'ori')
 def addr(self,t,label):self.fix.append((len(self.rows),label,'hi'));self.i(15,t,'zero',0,'lui');self.fix.append((len(self.rows),label,'lo'));self.i(13,t,t,0,'ori')
 def mov(self,d,s):self.rr(33,d,s,'zero','addu')
 def add(self,t,s,n):self.i(9,t,s,n,'addiu')
 def mem(self,op,t,n,s,owner=None,span=4,width=4):
  names={35:'lw',36:'lbu',37:'lhu',43:'sw'}
  if owner is not None:self.policy.append({'pc':self.base+4*len(self.rows),'kind':'Write' if op==43 else 'Read','address':owner,'bytes':span,'width':width})
  self.i(op,t,s,n,names[op])
 def lw(self,t,n,s,owner=None,span=4):self.mem(35,t,n,s,owner,span)
 def sw(self,t,n,s,owner=None,span=4):self.mem(43,t,n,s,owner,span)
 def b(self,op,s,t,label):self.fix.append((len(self.rows),label,'branch'));self.emit(op<<26|R[s]<<21|R[t]<<16,f'branch{op} {s},{t},{label}')
 def j(self,target,link=False):
  if isinstance(target,str):self.fix.append((len(self.rows),target,'jump'));v=0
  else:v=target
  self.emit((3 if link else 2)<<26|(v>>2&0x3ffffff),f'{"jal" if link else "j"} {target}')
 def jr(self,r):self.emit(R[r]<<21|8,'jr '+r)
 def nop(self):self.emit(0,'nop')
 def finish(self):
  for i,l,k in self.fix:
   r=self.rows[i];v=self.labels[l]
   if k=='branch':v=(v-r['pc']-4)//4;need(-32768<=v<=32767,'Branch range')
   if k=='jump':v=v>>2&0x3ffffff
   if k=='hi':v=v>>16
   r['word']|=v&(0x3ffffff if k=='jump'else 65535)
  return b''.join(struct.pack('<I',r['word'])for r in self.rows)
def save(a,regs,size):
 a.add('sp','sp',-size)
 for i,r in enumerate(regs):a.sw(r,i*4,'sp')
def restore(a,regs,size):
 for i,r in enumerate(regs):a.lw(r,i*4,'sp')
 a.add('sp','sp',size)
def check(a,r,value,fail,tmp='t7'):
 a.li(tmp,value);a.b(5,r,tmp,fail);a.nop()
def meta(a,r,o):a.lw(r,o,'t6',ARENA+o);a.nop()
def invalidate(a):a.sw('zero',24,'t6',ARENA+24);a.li('t7',2);a.sw('t7',4,'t6',ARENA+4)
def identity(a,fail,dirfail=None):
 dirfail=dirfail or fail
 # All scratch registers t6(base),t7,v1; return address t9 is untouched.
 for o,value in [(0,MAGIC),(60,CANARY),(4,1)]:meta(a,'v1',o);check(a,'v1',value,fail)
 a.li('t7',0x80150000);a.mem(37,'v1',0xdd6,'t7');a.nop();check(a,'v1',ORIGIN&65535,dirfail)
 a.li('t7',0x80150000);a.mem(37,'v1',0xdd8,'t7');a.nop();check(a,'v1',ORIGIN>>16,dirfail)
 a.li('t7',0x80150000);a.lw('v1',0xe58,'t7');a.nop();check(a,'v1',LENGTH,dirfail)

def generate():
 a=Assembler(HELPER);small=['t6','t7','t8','t9','v1']
 # Init is reached only after original InitHeap; recreate original RA load.
 a.label('init_entry');save(a,small,24);a.li('t6',ARENA);a.sw('zero',24,'t6',ARENA+24)
 a.mov('t7','t6');a.li('t8',16);a.label('init_zero')
 a.sw('zero',0,'t7',ARENA,64);a.add('t7','t7',4);a.add('t8','t8',-1);a.b(5,'t8','zero','init_zero');a.nop()
 a.li('t7',CANARY);a.sw('t7',60,'t6',ARENA+60)
 a.li('t7',ARENA+1984);a.li('t8',16);a.label('tail_zero')
 a.sw('zero',0,'t7',ARENA+1984,64);a.add('t7','t7',4);a.add('t8','t8',-1);a.b(5,'t8','zero','tail_zero');a.nop()
 a.li('t7',MAGIC);a.sw('t7',0,'t6',ARENA);restore(a,small,24)
 a.i(15,'ra','zero',0x8014,'lui');a.lw('ra',-0x4190,'ra');a.j(0x80054310);a.nop()
 # No global pointer writes, no JAL and no HI/LO/coprocessor access.
 for kind,mode,index,ptr,resume in [('async','s1','s4','s0',0x80058e04),('sync','a0','a2','t0',0x8005904c)]:
  a.label(kind+'_entry');save(a,small,24);a.mov('t6',mode);a.mov('t7',index);a.mov('t8',ptr);a.addr('t9',kind+'_tail');a.j('guard');a.nop()
  a.label(kind+'_tail');a.mov(ptr,'t8');restore(a,small,24);a.j(resume);a.li('v0',-1)
 a.label('guard');check(a,'t6',17,'guard_return',tmp='v1');a.add('t7','t7',-179);a.i(11,'v1','t7',3,'sltiu');a.b(4,'v1','zero','guard_return');a.nop()
 check(a,'t8',-1,'guard_return',tmp='v1');a.li('t6',ARENA);identity(a,'guard_return','guard_invalidate')
 for o,value in [(24,7),(8,LBA),(12,LENGTH),(16,17),(20,FIRSTCOUNT),(28,ORIGIN)]:meta(a,'v1',o);check(a,'v1',value,'guard_return')
 a.mov('t7','zero')
 for o in range(36,60,4):meta(a,'v1',o);a.rr(38,'t7','t7','v1','xor')
 meta(a,'v1',32);a.b(5,'v1','t7','guard_return');a.nop()
 # Recheck publication/lifetime after the non-atomic read sequence.
 meta(a,'v1',4);check(a,'v1',1,'guard_return');meta(a,'v1',24);check(a,'v1',7,'guard_return')
 a.li('t8',BIAS);a.label('guard_return');a.jr('t9');a.nop()
 a.label('guard_invalidate');invalidate(a);a.jr('t9');a.nop()
 # VM fetch adapter preserves opcode v1 and returns exactly one v0 increment.
 a.label('scope_entry');save(a,small,24);a.li('t6',ARENA);a.li('t7',0x80010be9);a.b(4,'v0','t7','scope_start');a.nop()
 a.li('t7',0x80010c77);a.b(5,'v0','t7','scope_return');a.nop();a.j('scope_end');a.nop()
 a.label('scope_start');meta(a,'t8',0);check(a,'t8',MAGIC,'scope_end');meta(a,'t8',4);a.b(5,'t8','zero','scope_end');a.nop()
 a.li('t7',0x8013bd3c);a.lw('t8',0,'t7');a.nop();check(a,'t8',0x8019b9c0,'scope_end')
 a.mem(36,'t9',0x10,'t8');a.nop();check(a,'t9',255,'scope_end');a.mem(36,'t9',0x12,'t8');a.nop();check(a,'t9',1,'scope_end')
 a.li('t7',1);a.sw('t7',4,'t6',ARENA+4);a.j('scope_return');a.nop()
 a.label('scope_end');invalidate(a)
 a.label('scope_return');restore(a,small,24);a.j(0x80069d38);a.add('v0','v0',1)
 # Header completion adapter: preserve original result until original branch.
 allregs=['t0','t1','t2','t3','t4','t5','t6','t7','t8','t9','v1']
 a.label('fill_entry');save(a,allregs,48);a.li('t6',ARENA)
 check(a,'s5',17,'fill_return');check(a,'s2',189,'fill_return');meta(a,'v1',4);check(a,'v1',1,'fill_return')
 a.b(5,'v0','zero','fill_fail');a.nop();check(a,'s3',-1,'fill_fail');check(a,'s4',3,'fill_fail');check(a,'s6',3,'fill_fail');check(a,'s7',0x801c0000,'fill_fail')
 identity(a,'fill_fail');meta(a,'v1',16);a.b(5,'v1','zero','fill_fail');a.nop();a.li('t7',17);a.sw('t7',16,'t6',ARENA+16)
 a.li('t7',0x8011d0fc);a.lw('v1',0,'t7');a.nop();check(a,'v1',-1,'fill_fail')
 a.li('t5',0x801c0598);a.li('t4',3);a.li('t9',1432);a.mov('t8','zero');a.add('t6','t6',36)
 a.label('fill_pair');a.lw('t0',0,'t5');a.lw('t1',4,'t5');a.nop();a.rr(43,'t3','t1','t0','sltu');a.b(5,'t3','zero','fill_pair_fail');a.nop()
 a.rr(35,'t2','t1','t0','subu');a.li('t7',0x7ffffffc);a.rr(43,'t3','t2','t7','sltu');a.b(4,'t3','zero','fill_pair_fail');a.nop()
 a.rr(33,'t2','t1','t9','addu');a.rr(43,'t3','t2','t1','sltu');a.b(5,'t3','zero','fill_pair_fail');a.nop();a.add('t7','t2',4);a.rr(43,'t3','t7','t2','sltu');a.b(5,'t3','zero','fill_pair_fail');a.nop()
 a.li('t2',LENGTH);a.rr(43,'t3','t2','t7','sltu');a.b(5,'t3','zero','fill_pair_fail');a.nop()
 a.sw('t0',0,'t6',ARENA+36,24);a.sw('t1',4,'t6',ARENA+36,24);a.lw('t2',0,'t6',ARENA+36,24);a.lw('t3',4,'t6',ARENA+36,24);a.b(5,'t0','t2','fill_pair_fail');a.nop();a.b(5,'t1','t3','fill_pair_fail');a.nop()
 a.rr(38,'t8','t8','t2','xor');a.rr(38,'t8','t8','t3','xor');a.add('t5','t5',8);a.add('t6','t6',8);a.add('t9','t9',8);a.add('t4','t4',-1);a.b(5,'t4','zero','fill_pair');a.nop()
 a.li('t6',ARENA)
 for o,value in [(8,LBA),(12,LENGTH),(20,FIRSTCOUNT),(28,ORIGIN)]:a.li('t7',value);a.sw('t7',o,'t6',ARENA+o)
 a.sw('t8',32,'t6',ARENA+32);meta(a,'v1',4);check(a,'v1',1,'fill_fail');a.li('t7',7);a.label('publish_valid');a.sw('t7',24,'t6',ARENA+24);a.j('fill_return');a.nop()
 a.label('fill_pair_fail');a.li('t6',ARENA)
 a.label('fill_fail');invalidate(a)
 a.label('fill_return');restore(a,allregs,48);a.b(4,'v0','s3','original_failure');a.emit(R['s4']<<21|R['s2']<<16|R['v0']<<11|4,'sllv v0,s2,s4')
 a.j(0x800589c4);a.nop();a.label('original_failure');a.j(0x80058894);a.nop()
 helper=a.finish();need(len(helper)<=1920,'Helper exceeds fixed 1920-byte budget: '+str(len(helper)))
 # Bootstrap is an entry shim, with no GP dependency and preserved loader SP/RA.
 b=Assembler(CARRIER);b.label('bootstrap_entry');b.add('sp','sp',-24);b.sw('ra',20,'sp');b.li('t0',CARRIER+128);b.li('t1',HELPER);b.li('t2',1920);b.label('copy_begin')
 b.lw('t3',0,'t0');b.add('t0','t0',4);b.sw('t3',0,'t1',HELPER,1920);b.add('t2','t2',-4);b.b(5,'t2','zero','copy_begin');b.add('t1','t1',4)
 b.label('copy_end');b.label('flush_call');b.j(0x8010b140,True);b.nop();b.label('flush_return');b.lw('ra',20,'sp');b.add('sp','sp',24);b.j(0x80054274);b.nop()
 bootstrap=b.finish();need(len(bootstrap)<=128,'Bootstrap exceeds128B')
 labels={**a.labels,**b.labels,'original_entry':0x80054274,'init_return':0x80054310}
 functions=[{'name':k,'entry':a.labels[k+'_entry'],'returns':rs,'max_stack_bytes':48 if k=='fill' else 24}for k,rs in [('init',[0x80054310]),('async',[0x80058e04]),('sync',[0x8005904c]),('scope',[0x80069d38]),('fill',[0x800589c4,0x80058894])]]
 for f in functions:f['allowed_registers']={'init':['ra'],'async':['s0','v0'],'sync':['t0','v0'],'scope':['v0'],'fill':['v0']}[f['name']]
 return {'helper':helper,'bootstrap':bootstrap,'carrier':bootstrap.ljust(128,b'\0')+helper.ljust(1920,b'\0'),'rows':a.rows,'bootstrap_rows':b.rows,'labels':labels,'access_policy':a.policy+b.policy,'functions':functions,'metadata':{'magic':MAGIC,'canary':CANARY,'active_state':1,'ended_state':2,'initialized_state':0}}
if __name__=='__main__':
 x=generate();print('helper',len(x['helper']),'bootstrap',len(x['bootstrap']))
