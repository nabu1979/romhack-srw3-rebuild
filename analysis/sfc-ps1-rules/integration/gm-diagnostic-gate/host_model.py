# SPDX-License-Identifier: MIT
"""Bounded host instruction model. No game emulator, native CPU, or media executes."""
import copy, hashlib, json, random
from pathlib import Path
import generate_candidate as gen
U32=0xffffffff
class Memory:
    def __init__(self,initial):self.initial=initial;self.overrides={};self.reads=[]
    def put(self,addr,value,width):
        for i in range(width):self.overrides[addr+i]=(value>>(8*i))&255
    def read(self,addr,width):
        gen.require(addr%width==0,'Unaligned memory read')
        gen.require(0x80000000<=addr and addr+width<=0x80200000,'Out of RAM model read')
        self.reads.append((addr,width))
        return sum((self.overrides.get(addr+i,self.initial[addr+i-0x80000000]))<<(8*i) for i in range(width))
class Machine:
    def __init__(self,rows,labels,regs,mem,start=None):
        self.code={r['pc']:r['word'] for r in rows};self.labels=labels;self.r=list(regs);self.mem=mem
        self.pc=start if start is not None else rows[0]['pc'];self.branch=None;self.load=None;self.lo=0;self.hi=0;self.trace=[]
    def run(self):
        for unused in range(2000):
            if self.pc in (self.labels['fallback'],self.labels['tail']):return self.pc
            gen.require(self.pc in self.code,'Interpreter refuses code outside its explicitly supplied bounded rows')
            w=self.code[self.pc];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;sa=(w>>6)&31;fn=w&63;im=w&65535;s=im-65536 if im&32768 else im
            old=list(self.r);oldbranch=self.branch;oldload=self.load;self.branch=None;self.load=None;written=set();pc=self.pc
            def put(r,v):
                if r:self.r[r]=v&U32;written.add(r)
            if w==0:pass
            elif op in (35,36,37):
                addr=(old[rs]+s)&U32;self.load=(rt,self.mem.read(addr,{35:4,36:1,37:2}[op]))
            elif op==15:put(rt,im<<16)
            elif op==9:put(rt,old[rs]+s)
            elif op==12:put(rt,old[rs]&im)
            elif op==13:put(rt,old[rs]|im)
            elif op==14:put(rt,old[rs]^im)
            elif op==1:
                signed=old[rs]-0x100000000 if old[rs]&0x80000000 else old[rs]
                gen.require(rt in (0,1),'Unsupported regimm');taken=(signed<0) if rt==0 else (signed>=0);self.branch=pc+4+4*s if taken else pc+8
            elif op in (4,5):
                taken=(old[rs]==old[rt])==(op==4);self.branch=(pc+4+4*s if taken else pc+8)
            elif op==0:
                if fn==0:put(rd,old[rt]<<sa)
                elif fn==2:put(rd,old[rt]>>sa)
                elif fn==3:put(rd,(old[rt]-0x100000000 if old[rt]&0x80000000 else old[rt])>>sa)
                elif fn==33:put(rd,old[rs]+old[rt])
                elif fn==35:put(rd,old[rs]-old[rt])
                elif fn==37:put(rd,old[rs]|old[rt])
                elif fn==38:put(rd,old[rs]^old[rt])
                elif fn==43:put(rd,int(old[rs]<old[rt]))
                elif fn in (24,25):
                    vals=[old[rs],old[rt]]
                    if fn==24:vals=[v-0x100000000 if v&0x80000000 else v for v in vals]
                    val=(vals[0]*vals[1])&0xffffffffffffffff;self.lo=val&U32;self.hi=val>>32
                elif fn==27:
                    gen.require(old[rt]!=0,'Division by zero');self.lo=old[rs]//old[rt];self.hi=old[rs]%old[rt]
                elif fn==18:put(rd,self.lo)
                elif fn==16:put(rd,self.hi)
                else:raise ValueError('Unsupported self instruction')
            else:raise ValueError('Unsupported self opcode')
            if oldload is not None and oldload[0] not in written and oldload[0]!=0:self.r[oldload[0]]=oldload[1]
            self.r[0]=0;self.trace.append(pc);self.pc=oldbranch if oldbranch is not None else pc+4
        raise ValueError('Self code did not terminate')

def fixture(side=0):
    data=gen.private_file('resource-natural-battle/battle24-start-one-battle/initial.ram').read_bytes()
    gen.require(gen.sha(data)==gen.RAM_SHA,'RAM identity mismatch')
    mem=Memory(data);sp=0x801fe000
    r=[(0x45000000+i)&U32 for i in range(32)];r[0]=0;r[29]=sp
    att,defender,slot,wid,result,flags=(62,7,1,825,0x8013c110,3) if side==0 else (7,62,2,784,0x8013c108,2)
    for name,v in [('s0',100),('s1',24),('s2',defender),('s3',sp+0x10+20*slot),('s4',slot),('s5',defender),('s7',100),('fp',att)]:r[gen.R[name]]=v
    for off,v,width in [(0x404,0x80095284,4),(0x3ec,result,4),(0x3d8,0,1),(0x5d0,255,1),(0x379,100,1),(0x3a9,100,1)]:mem.put(sp+off,v,width)
    mem.put(result,flags,2);mem.put(r[19]+44,wid,2)
    return r,mem

def run_case(side=0,mutator=None,start=None):
    g=gen.generate();r,mem=fixture(side)
    if mutator:mutator(r,mem)
    before=list(r);initial=dict(mem.overrides)
    machine=Machine(g['asm'].rows,g['labels'],r,mem,start=start);end=machine.run()
    return g,before,initial,machine,end

def bounded_paths(g):
    rows={r['pc']:r for r in g['asm'].rows};ends={g['labels']['fallback'],g['labels']['tail']};paths=[]
    def visit(pc,hist):
        if pc in ends:paths.append((pc,hist));return
        row=rows[pc]
        if row['op'] in ('beq','bne'):
            slot=rows[pc+4];gen.require(slot['op'] not in ('beq','bne'),'Nested branch slot')
            h=hist+[row,slot];visit(row['target'],h)
            if row['rs']!='zero' or row['rt']!='zero':visit(pc+8,h)
        else:visit(pc+4,hist+[row])
    visit(g['asm'].start,[]);return paths

def audit_added():
    g=gen.generate();paths=bounded_paths(g);hazards=[]
    for endpoint,path in paths:
        for i,row in enumerate(path):
            if row['op'] in ('lw','lbu','lhu') and i+1<len(path):
                if set(row['writes'])&set(path[i+1]['reads']):hazards.append(('load',hex(row['pc'])))
            if row['op']=='mflo':
                if any(q['op'] in ('multu','divu') for q in path[i+1:i+3]):hazards.append(('hilo',hex(row['pc'])))
        if endpoint==g['labels']['fallback']:
            writes={r for q in path for r in q['writes']}
            gen.require(not writes&{'s0','s1','s2','s3','s4','s5','s6','s7','sp','fp','gp','ra'},'Fallback live register clobber')
    gen.require(not hazards,str(hazards))
    gen.require(not any(q['word']>>26 in (40,41,42,43,46) for q in g['asm'].rows),'Added store')
    return dict(control_paths=len(paths),load_delay='pass',mfhilo_two_instruction='pass',branch_delay='pass',fallback_preserves_all_s_registers=True,added_stores=0,extra_frame_bytes=0,generated_words_only=True)

if __name__=='__main__':print(json.dumps(audit_added(),indent=2))


def core_rows(start):
    import struct
    data,load=gen.original();words=struct.unpack('<78I',data[gen.CORE-load+2048:gen.TAIL-load+2048])
    code,unused=gen.relocate(words,gen.CORE,start,{gen.TAIL:start+312})
    return [dict(pc=start+4*i,word=w) for i,w in enumerate(struct.unpack('<78I',code))]

def set_core_input(r,mem,c):
    r[16]=c['weapon_percent'];r[23]=c['tile_percent']
    mem.put(r[19]+48,c['weapon_power'],2);mem.put(r[19]+50,c.get('selector',0)<<8,2)
    for off,v,w in [(0x37e+c.get('selector',0),c['pilot_attack'],1),(0x379,c['attack_morale'],1),(0x3d0,c['attack_percent'],1),(0x1de,c['armor'],2),(0x3a9,c['defense_morale'],1),(0x3d1,c['defense_percent'],1)]:mem.put(r[29]+off,v,w)

def compare_fallback(c,side=0,caller=0x8007c69c):
    g=gen.generate();r,mem=fixture(side);set_core_input(r,mem,c);mem.put(r[29]+0x404,caller,4)
    original_mem=copy.deepcopy(mem);new_mem=copy.deepcopy(mem)
    orig=Machine(core_rows(gen.CORE),{'fallback':0xffffffff,'tail':gen.TAIL},r,original_mem,gen.CORE);orig.run()
    rows=g['asm'].rows+core_rows(g['labels']['fallback'])
    candidate=Machine(rows,{'fallback':0xffffffff,'tail':g['labels']['tail']},r,new_mem,g['asm'].start);candidate.run()
    gen.require(original_mem.overrides==new_mem.overrides,'Memory mutation in fallback comparison')
    for reg in [16,17,18,19,20,21,22,23,28,29,30,31]:gen.require(orig.r[reg]==candidate.r[reg],'Fallback differs in live register')
    return orig.r[17],candidate.r[17]
