# SPDX-License-Identifier: MIT
"""Fixed, self-authored 76-byte startup shim and bounded host model.

Code bytes exist only in memory. No EXE, patch, sector or media writer is present.
The model's input checks are host preconditions, not guards in the native shim.
The original FlushCache service is an opaque ABI model, not CPU execution.
"""
import hashlib,json,struct

ENTRY=0x8013c000
SLOT=128
SOURCE=0x8013c080
OWNER=0x8015d974
LENGTH=832
OWNER_END=OWNER+LENGTH
ORIGINAL_ENTRY=0x80054274
FLUSH=0x8010b140
FRAME=24
CLEAR=(0x8013be70,0x8015d970)
HEAP_END=0x801f8004
REGS='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
R={n:i for i,n in enumerate(REGS)}
CALLER=[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25,31]
PRESERVED=list(range(16,24))+[28,29,30]

def need(ok,message):
    if not ok:raise ValueError(message)

def sha(data):return hashlib.sha256(data).hexdigest()
def overlap(a,b):return max(0,min(a[1],b[1])-max(a[0],b[0]))

def generate(entry=ENTRY,source=SOURCE,destination=OWNER,length=LENGTH):
    # This finite unit intentionally rejects alternative copy layouts/counts.
    need(all(type(v) is int for v in (entry,source,destination,length)),'Integer-only fixed layout')
    need((entry,source,destination,length)==(ENTRY,SOURCE,OWNER,LENGTH),'Unsupported bootstrap layout')
    rows=[];labels={};fix=[]
    def emit(word,name,reads=(),writes=(),target=None):
        rows.append(dict(pc=ENTRY+4*len(rows),word=word,name=name,reads=list(reads),writes=list(writes),target=target))
    def i(op,t,s,n,name):
        reads=() if op==15 else (s,)
        if op==43:reads=(s,t)
        emit(op<<26|R[s]<<21|R[t]<<16|(n&65535),name,reads,() if op==43 else (t,))
    def li(t,n):
        if -32768<=n<=32767:i(9,t,'zero',n,'addiu')
        else:i(15,t,'zero',n>>16,'lui');i(13,t,t,n&65535,'ori')
    def label(name):labels[name]=ENTRY+4*len(rows)
    def jump(target,link=False):
        pc=ENTRY+4*len(rows)
        need((pc|target)&3==0 and (pc+4)&0xf0000000==target&0xf0000000,'J region/alignment')
        emit((3 if link else 2)<<26|((target>>2)&0x3ffffff),'jal' if link else 'j',(),('ra',) if link else (),target)
    label('entry');i(9,'sp','sp',-FRAME,'addiu');i(43,'ra','sp',20,'sw')
    li('t0',SOURCE);li('t1',OWNER);li('t2',LENGTH)
    label('copy_begin');i(35,'t3','t0',0,'lw');i(9,'t0','t0',4,'addiu');i(43,'t3','t1',0,'sw')
    i(9,'t2','t2',-4,'addiu');fix.append((len(rows),'copy_begin'))
    emit(5<<26|R['t2']<<21,'bne',('t2','zero'));i(9,'t1','t1',4,'addiu')
    label('copy_end');label('flush_call');jump(FLUSH,True);emit(0,'nop')
    label('flush_return');i(35,'ra','sp',20,'lw');i(9,'sp','sp',FRAME,'addiu')
    jump(ORIGINAL_ENTRY);emit(0,'nop')
    for index,name in fix:
        row=rows[index];delta=(labels[name]-row['pc']-4)//4
        need(-32768<=delta<=32767,'Branch range');row['word']|=delta&65535;row['target']=labels[name]
    payload=b''.join(struct.pack('<I',r['word']) for r in rows)
    need(len(payload)==76 and len(payload)<=SLOT,'Bootstrap fixed budget')
    return dict(payload=payload,rows=rows,labels=labels)


def static_audit(g):
    rows=g['rows'];hazards=[]
    for index,row in enumerate(rows):
        if row['name']=='lw' and set(row['writes'])&set(rows[index+1]['reads']):hazards.append(row['pc'])
        if row['name'] in ('j','jal','bne'):
            need(rows[index+1]['name'] not in ('j','jal','bne'),'Transfer in delay slot')
    need(not hazards,'Load-delay hazard')
    need(not any('gp' in r['reads']+r['writes'] for r in rows),'Unexpected GP dependency')
    need([(r['name'],r['target']) for r in rows if r['name'] in ('j','jal')]==[('jal',FLUSH),('j',ORIGINAL_ENTRY)],'Unexpected transfer')
    need([r['name'] for r in rows if r['name']=='sw']==['sw','sw'],'Unexpected store sites')
    need(overlap((OWNER,OWNER_END),CLEAR)==0,'Owner intersects original clear')
    need(overlap((SOURCE,SOURCE+LENGTH),CLEAR)==LENGTH,'Source must be copied before clear')
    need(SOURCE==ENTRY+SLOT and SOURCE+LENGTH<=ENTRY+2048,'Source geometry')
    return dict(instructions=len(rows),load_delay_safe=True,gp_independent=True,
                store_sites=2,copy_delay_updates_destination=True,flush_call_sites=1,
                original_entry_jump_sites=1,original_clear_excludes_owner=True,
                source_is_destroyed_by_later_original_clear=True)


class BootstrapMachine:
    """Decode only this selfcode; explicit MIPS-I pending load/branch semantics.

    FlushCache is modeled by a service that returns to the JAL continuation,
    preserves callee-saved/SP/GP and may clobber every caller-saved register.
    Its four argument-home writes are modeled separately from shim stores.
    """
    def __init__(self,payload,sp=0x801f7000,ra=0x80012340,gp=0x13579bdf,code=None,poison_flush=True):
        need(type(payload) is bytes and len(payload)==LENGTH,'Require immutable 832-byte source')
        need(type(sp) is int and 0x80000000+FRAME<=sp<=0x80200000 and sp%8==0,'Unsupported incoming stack')
        for span in [(ENTRY,ENTRY+SLOT),(SOURCE,SOURCE+LENGTH),(OWNER,OWNER_END),CLEAR]:
            need(overlap((sp-FRAME,sp),span)==0,'Incoming frame overlaps code/source/owner/clear')
        need(type(ra) is int and 0<=ra<=0xffffffff and ra%4==0,'Unsupported incoming RA')
        need(type(gp) is int and 0<=gp<=0xffffffff,'Unsupported GP')
        g=generate();self.labels=g['labels'];self.code={r['pc']:r['word'] for r in g['rows']} if code is None else dict(code)
        self.r=[(0x91730000+17*i)&0xffffffff for i in range(32)];self.r[0]=0
        self.r[R['sp']]=sp;self.r[R['ra']]=ra;self.r[R['gp']]=gp;self.incoming=list(self.r)
        self.mem={};self.reads=[];self.writes=[];self.flush_writes=[];self.trace=[];self.flush_calls=[]
        self.original_source=payload;self.frame=(sp-FRAME,sp);self.poison_flush=poison_flush
        self.seed(SOURCE,payload);self.seed(OWNER,bytes([0xa5])*LENGTH)
        for at in [SOURCE-4,SOURCE+LENGTH,OWNER-4,OWNER_END,sp-FRAME-4,sp]:self.seed(at,b'EDGE')
        self.seed(sp-FRAME,bytes([0xcc])*FRAME)
        self.pc=ENTRY;self.branch=None;self.load=None;self.at_flush=None
    def seed(self,at,data):
        for i,v in enumerate(data):self.mem[at+i]=v
    def blob(self,at,count):return bytes(self.mem[at+i] for i in range(count))
    def read(self,at):
        need(at%4==0,'Unaligned read')
        need(SOURCE<=at<=SOURCE+LENGTH-4 or at==self.frame[0]+20,'Unexpected bootstrap data read')
        self.reads.append(at);return int.from_bytes(self.blob(at,4),'little')
    def write(self,at,value):
        need(at%4==0,'Unaligned write')
        need(OWNER<=at<=OWNER_END-4 or at==self.frame[0]+20,'Unexpected bootstrap write')
        self.writes.append((at,value&0xffffffff));self.seed(at,(value&0xffffffff).to_bytes(4,'little'))
    def flush(self):
        need(self.branch is None and self.load is None,'Pending delay at opaque call')
        need(self.blob(OWNER,LENGTH)==self.original_source,'Owner bytes wrong at FlushCache')
        need(len([at for at,v in self.writes if OWNER<=at<OWNER_END])==208,'Copy count at flush')
        return_pc=self.r[R['ra']];need(return_pc==self.labels['flush_return'],'JAL continuation')
        self.at_flush=dict(source_pointer=self.r[R['t0']],destination_pointer=self.r[R['t1']],remaining=self.r[R['t2']],sp=self.r[R['sp']])
        self.flush_calls.append(dict(target=FLUSH,return_pc=return_pc))
        if self.poison_flush:
            for r in CALLER:self.r[r]=(0xde000000+r*101)&0xffffffff
            for offset in range(0,16,4):
                at=self.r[R['sp']]+offset;self.flush_writes.append(at);self.seed(at,b'HOME')
        self.pc=return_pc
    def run(self):
        for unused in range(2000):
            if self.pc==ORIGINAL_ENTRY:
                need(self.branch is None and self.load is None,'Unretired delay at original entry');return self
            if self.pc==FLUSH:self.flush();continue
            need(self.pc in self.code,'Non-code/padding fetch')
            pc=self.pc;w=self.code[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
            im=w&65535;imm=im-65536 if im&32768 else im
            old=list(self.r);branch=self.branch;load=self.load;self.branch=None;self.load=None;written=set()
            def put(reg,value):
                if reg:self.r[reg]=value&0xffffffff;written.add(reg)
            if w==0:pass
            elif op==9:put(rt,old[rs]+imm)
            elif op==15:put(rt,im<<16)
            elif op==13:put(rt,old[rs]|im)
            elif op==35:self.load=(rt,self.read((old[rs]+imm)&0xffffffff))
            elif op==43:self.write((old[rs]+imm)&0xffffffff,old[rt])
            elif op==5:self.branch=pc+4+4*imm if old[rs]!=old[rt] else pc+8
            elif op in (2,3):
                self.branch=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
                if op==3:put(R['ra'],pc+8)
            else:raise ValueError('Unapproved selfcode opcode')
            if load is not None and load[0] not in written and load[0]:self.r[load[0]]=load[1]
            self.r[0]=0;self.trace.append(pc);self.pc=branch if branch is not None else pc+4
        raise ValueError('Bootstrap instruction bound exceeded')
    def check(self):
        need(self.pc==ORIGINAL_ENTRY,'Original entry was not reached')
        need(self.blob(OWNER,LENGTH)==self.original_source,'Owner copy differs')
        need(self.reads==list(range(SOURCE,SOURCE+LENGTH,4))+[self.frame[0]+20],'Exact read order')
        need([at for at,v in self.writes]==[self.frame[0]+20]+list(range(OWNER,OWNER_END,4)),'Exact store order')
        need(len(self.flush_calls)==1,'FlushCache call count')
        need(self.at_flush==dict(source_pointer=SOURCE+LENGTH,destination_pointer=OWNER_END,remaining=0,sp=self.frame[0]),'Loop boundary')
        need(all(self.r[r]==self.incoming[r] for r in PRESERVED+[R['ra']]),'Caller SP/RA/callee-save restore')
        for at in [SOURCE-4,SOURCE+LENGTH,OWNER-4,OWNER_END,self.frame[0]-4,self.frame[1]]:
            need(self.blob(at,4)==b'EDGE','Boundary sentinel changed')
        return dict(copy_words=208,source_reads=208,owner_stores=208,saved_ra_stores=1,
                    flush_calls=1,restored_sp_ra=True,callee_saved_gp_preserved=True,
                    exact_copy_boundaries=True,load_branch_delays_modeled=True,
                    retired_selfcode_instructions=len(self.trace),opaque_flush_argument_home_writes=len(self.flush_writes))


def summary(payload=None):
    g=generate();static=static_audit(g)
    if payload is None:payload=bytes((i*37+19)&255 for i in range(LENGTH))
    result=BootstrapMachine(payload).run().check()
    return dict(status='SELF_BOOTSTRAP_ASSEMBLED_HOST_ONLY',active_bytes=len(g['payload']),reserved_bytes=SLOT,
        sha256=sha(g['payload']),entry=hex(ENTRY),source=[hex(SOURCE),hex(SOURCE+LENGTH)],
        owner=[hex(OWNER),hex(OWNER_END)],temporary_frame_bytes=FRAME,
        heap_base=hex(OWNER_END),heap_operand_before_addi_plus4=hex(OWNER_END-4),
        heap_size=hex(HEAP_END-OWNER_END),heap_end=hex(HEAP_END),
        static=static,host=result,original_cpu_or_bios_execution_checked=False,
        original_flushcache_effect_modeled_not_executed=True,native_runs=0,
        media_created=False,exe_or_patch_emitted=False)

if __name__=='__main__':print(json.dumps(summary(),indent=2,sort_keys=True))
