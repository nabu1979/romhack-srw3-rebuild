# SPDX-License-Identifier: MIT
"""Self-authored fixed-layout PS-X EXE wrapper, fixture stage only.

No original executable, media, BIOS, or game opcodes are embedded. Contract
patch preimages are derived from an explicitly SHA-256-gated caller input.
Runtime CRC32 detects transport corruption, not malicious substitutions.
Full mode retains the original whole-body CRC and is the default. Reduced mode
omits that CRC call/check. It gates all target patch preimages before any helper
I/O and again before publication; either mismatch stops before target entry.
Non-hook body corruption is not runtime-detected.
The SHA-gated offline contract, exact reads/header, helper CRC and all-word patch
gate remain. This relies on offline/media integrity and ordinary PS1 loading
assumptions, and makes no malicious-authenticity claim.
"""
import hashlib
import re
import struct
import zlib

BASE, SCRATCH, AUX, STATE = 0x801e8000, 0x801e8800, 0x801f6004, 0x801f6fc4
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
R={r:i for i,r in enumerate(REG)}
PRESERVE=['ra','gp','a0','a1']+[f's{i}' for i in range(8)]+['fp']
FRAME=80

def need(ok, why):
    if not ok: raise ValueError(why)

def sha(b): return hashlib.sha256(b).hexdigest()
def word(b,o): return struct.unpack_from('<I',b,o)[0]

class Asm:
    def __init__(self,base): self.base=base; self.rows=[]; self.labels={}; self.fix=[]
    @property
    def pc(self): return self.base+len(self.rows)*4
    def label(self,s): need(s not in self.labels,'Duplicate label'); self.labels[s]=self.pc
    def emit(self,w,s): self.rows.append(dict(pc=self.pc,word=w,asm=s))
    def nop(self): self.emit(0,'nop')
    def i(self,op,t,s,n,name): self.emit(op<<26|R[s]<<21|R[t]<<16|(n&65535),f'{name} {t},{s},{n}')
    def rr(self,fn,d,s,t,name): self.emit(R[s]<<21|R[t]<<16|R[d]<<11|fn,f'{name} {d},{s},{t}')
    def shift(self,fn,d,t,n): self.emit(R[t]<<16|R[d]<<11|n<<6|fn,f'shift{fn} {d},{t},{n}')
    def li(self,t,n):
        if -32768<=n<=32767:self.i(9,t,'zero',n,'addiu')
        else:self.i(15,t,'zero',n>>16,'lui');self.i(13,t,t,n&65535,'ori')
    def addr(self,t,l):
        self.fix.append((len(self.rows),l,'hi'));self.i(15,t,'zero',0,'lui')
        self.fix.append((len(self.rows),l,'lo'));self.i(13,t,t,0,'ori')
    def mov(self,d,s): self.rr(33,d,s,'zero','addu')
    def add(self,d,s,n): self.i(9,d,s,n,'addiu')
    def load(self,d,o,s,width=4): self.i({1:36,4:35}[width],d,s,o,'load');self.nop()
    def sw(self,t,o,s): self.i(43,t,s,o,'sw')
    def b(self,op,s,t,l): self.fix.append((len(self.rows),l,'branch'));self.emit(op<<26|R[s]<<21|R[t]<<16,f'b{op} {s},{t},{l}');self.nop()
    def jump(self,t,link=False):
        if isinstance(t,str):self.fix.append((len(self.rows),t,'jump'));v=0
        else:need((self.pc+4)&0xf0000000==t&0xf0000000 and t%4==0,'Jump region');v=t
        self.emit((3 if link else 2)<<26|((v>>2)&0x3ffffff),f'{"jal" if link else "j"} {t}');self.nop()
    def jr(self,r): self.emit(R[r]<<21|8,'jr '+r);self.nop()
    def call(self,t): self.jump(t,True)
    def ck(self,r,n,fail): self.li('t7',n);self.b(5,r,'t7',fail)
    def negative(self,r,fail): self.shift(2,'t7',r,31);self.b(5,'t7','zero',fail)
    def sys(self,n): self.li('a0',n);self.emit(12,'syscall');self.nop()
    def data(self,label,data):
        self.label(label)
        for (w,) in struct.iter_unpack('<I',data.ljust((len(data)+3)//4*4,b'\0')):self.emit(w,'data')
    def finish(self):
        for i,l,k in self.fix:
            row=self.rows[i];v=self.labels[l]
            if k=='branch':v=(v-row['pc']-4)//4;need(-32768<=v<=32767,'Branch range')
            if k=='hi':v>>=16
            if k=='jump':v=(v>>2)&0x3ffffff
            row['word']|=v&(0x3ffffff if k=='jump' else 65535)
        return b''.join(struct.pack('<I',r['word'])for r in self.rows)

def exe(body,base,entry,stack=0x801fff00):
    need(len(body)%2048==0 and base%4==0,'EXE aligned geometry')
    h=bytearray(2048);h[:8]=b'PS-X EXE'
    struct.pack_into('<IIII',h,0x10,entry,0,base,len(body));struct.pack_into('<I',h,0x30,stack)
    return bytes(h)+body

def make_contract(target,expected_sha,aux,patches,init_entry):
    need(sha(target)==expected_sha,'Private target SHA-256 gate')
    need(target[:8]==b'PS-X EXE' and len(target)>=4096,'PS-X EXE header')
    entry,gp,load,size=struct.unpack_from('<IIII',target,0x10)
    need(load>=0x80010000 and load%4==0 and size>0 and size%2048==0,'Target load geometry')
    need(load+size<=0x8013c800 and load<=entry<load+size and entry%4==0,'Target exclusive range/entry')
    need(len(target)==2048+size,'Exact target file length')
    need(word(target,0x28)==word(target,0x2c)==word(target,0x34)==0,'No loader BSS/stack-size side effects')
    need(len(aux)==4096 and AUX<=init_entry<STATE and init_entry%4==0,'Aux ownership/init entry')
    need(aux[STATE-AUX:]==b'\0'*64,'Initial dedicated state must be zero')
    out=[]
    for address,new in patches:
        need(load<=address<=load+size-4 and address%4==0 and 0<=new<=0xffffffff,'Patch owner/alignment')
        out.append((address,word(target,2048+address-load),new))
    need(len(out)==11 and len(set(p[0]for p in out))==11,'One heap word and five two-word hooks')
    return dict(entry=entry,gp=gp,load=load,size=size,header_crc=zlib.crc32(target[:2048]),
        body_crc=zlib.crc32(target[2048:]),aux_crc=zlib.crc32(aux),target_sha256=sha(target),aux_sha256=sha(aux),
        header_fields=[word(target,o)for o in range(0x10,0x38,4)],patches=out,init_entry=init_entry)

def generate(c, target_name='TARGET.EXE;1', guard_mode='full'):
    need(guard_mode in ('full','reduced'), 'Guard mode must be full or reduced')
    need(isinstance(target_name,str) and re.fullmatch(r'[A-Z0-9_]{1,8}\.[A-Z0-9_]{1,3};1',target_name) is not None, 'Target name must be uppercase ASCII root ISO8.3 with version ;1, without a path')
    need(target_name not in {'WRAP.EXE;1','SKIP.BIN;1','SYSTEM.CNF;1'}, 'Target must differ from loader, auxiliary and boot control files')
    a=Asm(BASE);a.label('entry');a.add('sp','sp',-FRAME)
    for i,r in enumerate(PRESERVE):a.sw(r,16+4*i,'sp')
    # Existing BIOS syscall API. Remember canonical entry critical-state.
    a.sys(1);a.sw('v0',68,'sp');a.sys(2)
    a.addr('a0','target_name');a.li('a1',1);a.call('open');a.mov('s0','v0');a.negative('v0','target_stop')
    a.mov('a0','s0');a.li('a1',SCRATCH);a.li('a2',2048);a.call('read');a.ck('v0',2048,'target_close_stop')
    a.label('header_validate');a.li('s1',SCRATCH+0x10);a.addr('s2','header_fields');a.li('s3',10)
    a.label('field_loop');a.load('t0',0,'s1');a.load('t1',0,'s2');a.b(5,'t0','t1','target_close_stop')
    a.add('s1','s1',4);a.add('s2','s2',4);a.add('s3','s3',-1);a.b(5,'s3','zero','field_loop')
    a.label('header_crc_begin');a.li('a0',SCRATCH);a.li('a1',2048);a.call('crc32');a.label('header_crc_end');a.ck('v0',c['header_crc'],'target_close_stop')
    a.label('target_body_read');a.mov('a0','s0');a.li('a1',c['load']);a.li('a2',c['size']);a.call('read');a.mov('s1','v0')
    a.mov('a0','s0');a.call('close');a.negative('v0','target_stop');a.ck('s1',c['size'],'target_stop')
    if guard_mode=='full':
        a.label('body_crc_begin');a.li('a0',c['load']);a.li('a1',c['size']);a.call('crc32');a.label('body_crc_end');a.ck('v0',c['body_crc'],'target_stop')
    if guard_mode=='reduced':
        # Target instructions must be admitted independently of helper I/O.
        a.label('target_preimage_begin');a.sys(1);a.addr('s1','patches');a.li('s2',11)
        a.label('target_preimage_loop');a.load('t0',0,'s1');a.load('t1',4,'s1');a.load('t2',0,'t0');a.b(5,'t1','t2','target_stop')
        a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','target_preimage_loop')
        a.label('target_preimage_verified');a.sys(2)
    a.label('target_valid');a.addr('a0','aux_name');a.li('a1',1);a.call('open');a.mov('s0','v0');a.negative('v0','fallback')
    a.mov('a0','s0');a.li('a1',AUX);a.li('a2',4096);a.call('read');a.mov('s1','v0')
    a.mov('a0','s0');a.call('close');a.negative('v0','target_stop');a.ck('s1',4096,'fallback')
    a.label('aux_crc_begin');a.li('a0',AUX);a.li('a1',4096);a.call('crc32');a.label('aux_crc_end');a.ck('v0',c['aux_crc'],'fallback');a.label('aux_validated')
    # No consumer may run until every preimage passed and state is initialized.
    a.sys(1);a.addr('s1','patches');a.li('s2',11)
    a.label('preimage_loop');a.load('t0',0,'s1');a.load('t1',4,'s1');a.load('t2',0,'t0');a.b(5,'t1','t2','target_stop' if guard_mode=='reduced' else 'handoff')
    a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','preimage_loop')
    # Aux code arrived through data DMA, so flush BEFORE its first execution.
    a.label('preimage_verified');a.label('pre_init_flush');a.call('flush');a.label('state_init');a.call(c['init_entry']);a.label('state_init_done')
    a.addr('s1','patches');a.li('s2',11);a.label('publish')
    a.load('t0',0,'s1');a.load('t1',8,'s1');a.sw('t1',0,'t0');a.add('s1','s1',12);a.add('s2','s2',-1);a.b(5,'s2','zero','publish')
    a.label('publication_done');a.jump('handoff');a.label('fallback');a.sys(1)
    a.label('handoff');a.call('flush');a.load('t0',68,'sp');a.b(4,'t0','zero','restore');a.sys(2)
    a.label('restore')
    for i,r in enumerate(PRESERVE):a.load(r,16+4*i,'sp')
    a.add('sp','sp',FRAME);a.label('handoff_jump');a.jump(c['entry'])
    a.label('target_close_stop');a.mov('a0','s0');a.call('close')
    a.label('target_stop');a.sys(1);a.label('diagnostic_stop');a.jump('diagnostic_stop')
    for name,selector in [('open',0x32),('read',0x34),('close',0x36)]:
        a.label(name);a.li('t2',0xb0);a.jr('t2')
        # Replace harmless jr delay with required BIOS selector.
        a.rows[-1]['word']=9<<26|R['t1']<<16|selector;a.rows[-1]['asm']=f'addiu t1,zero,{selector}'
    a.label('flush');a.li('t2',0xa0);a.jr('t2');a.rows[-1]['word']=9<<26|R['t1']<<16|0x44;a.rows[-1]['asm']='addiu t1,zero,68'
    # Small reflected CRC32, independently checked against stdlib zlib.
    a.label('crc32');a.li('v0',-1);a.li('t4',0xedb88320);a.label('crc_byte')
    a.load('t0',0,'a0',1);a.rr(38,'v0','v0','t0','xor');a.li('t1',8);a.label('crc_bit')
    a.i(12,'t2','v0',1,'andi');a.rr(35,'t2','zero','t2','subu');a.rr(36,'t2','t2','t4','and')
    a.shift(2,'v0','v0',1);a.rr(38,'v0','v0','t2','xor');a.add('t1','t1',-1);a.b(5,'t1','zero','crc_bit')
    a.add('a0','a0',1);a.add('a1','a1',-1);a.b(5,'a1','zero','crc_byte');a.li('t0',-1);a.rr(38,'v0','v0','t0','xor');a.jr('ra')
    a.label('code_end');a.data('target_name',b'cdrom:\\'+target_name.encode('ascii')+b'\0');a.data('aux_name',b'cdrom:\\SKIP.BIN;1\0')
    a.data('header_fields',struct.pack('<10I',*c['header_fields']));a.data('patches',b''.join(struct.pack('<III',*p)for p in c['patches']))
    body=a.finish();need(len(body)<=2048,f'Wrapper code/data exceeds first 2048B: {len(body)}')
    if guard_mode=='reduced':a.labels['publication_store']=a.labels['publish']+16
    stages={name:dict(begin=a.labels[name+'_crc_begin'],end=a.labels[name+'_crc_end'],bytes=size,crc_function_instructions=72*size+7)for name,size in [('header',2048),('body',c['size']),('aux',4096)] if name!='body' or guard_mode=='full'}
    return dict(exe=exe(body.ljust(4096,b'\0'),BASE,BASE),rows=a.rows,labels=a.labels,contract=c,code_data_bytes=len(body),frame=FRAME,stages=stages,target_name=target_name,guard_mode=guard_mode,runtime_body_crc=guard_mode=='full')
