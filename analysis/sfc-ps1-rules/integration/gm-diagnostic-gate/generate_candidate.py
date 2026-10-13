# SPDX-License-Identifier: MIT
"""In-memory, bounded candidate measurement. Never emits an EXE or applies a patch.

Original words are read for identity and relocation/size inspection here.
Separate bounded host tests may interpret the nominated 312-byte original core.
"""
from pathlib import Path
import hashlib, json, struct, os
def input_file(scope,relative):
    name='PHASE65_PRIVATE' if scope=='private' else 'PHASE65_REPO'
    value=os.environ.get(name)
    require(bool(value),'Missing explicit '+name+' input root')
    root=Path(value).expanduser().resolve();path=(root/relative).resolve()
    require(path.is_relative_to(root),'Input path escapes authorized root')
    require(path.is_file(),'Missing input: '+str(path))
    return path
def private_file(relative):return input_file('private',relative)
def repo_file(relative):return input_file('repo',relative)
START, CORE, TAIL, END=0x8007b598,0x8007b994,0x8007bacc,0x8007bc0c
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
RAM_SHA='80b650dc73976f26c4b113fcafabd72c03f2ed916a2227f4718c4bddbd512878'
REGS='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
R={n:i for i,n in enumerate(REGS)}
def require(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
class Asm:
    def __init__(self,start):self.start=start;self.rows=[];self.labels={};self.fix=[]
    @property
    def pc(self):return self.start+4*len(self.rows)
    def emit(self,w,op,reads=(),writes=(),**kw):
        self.rows.append(dict(pc=self.pc,word=w,op=op,reads=list(reads),writes=list(writes),**kw))
    def i(self,op,rt,rs,im):
        self.emit(op<<26|R[rs]<<21|R[rt]<<16|(im&65535),{9:'addiu',12:'andi',13:'ori',14:'xori',15:'lui',35:'lw',36:'lbu',37:'lhu'}[op], () if op==15 else (rs,),(rt,),imm=im,rs=rs,rt=rt)
    def r(self,fn,rd,rs,rt):self.emit(R[rs]<<21|R[rt]<<16|R[rd]<<11|fn,{33:'addu',35:'subu',37:'or',38:'xor',43:'sltu'}[fn],(rs,rt),(rd,),rs=rs,rt=rt,rd=rd)
    def shift(self,fn,rd,rt,n):self.emit(R[rt]<<16|R[rd]<<11|n<<6|fn,{0:'sll',2:'srl'}[fn],(rt,),(rd,),rt=rt,rd=rd,imm=n)
    def li(self,r,v):
        if 0<=v<=65535:self.i(13,r,'zero',v)
        else:self.i(15,r,'zero',v>>16);self.i(13,r,r,v&65535)
    def move(self,d,s):self.r(33,d,s,'zero')
    def nop(self):self.emit(0,'nop')
    def label(self,n):self.labels[n]=self.pc
    def branch(self,op,rs,rt,l):self.fix.append((len(self.rows),l));self.emit(op<<26|R[rs]<<21|R[rt]<<16,'beq' if op==4 else 'bne',(rs,rt),(),rs=rs,rt=rt)
    def jump(self,l):self.branch(4,'zero','zero',l);self.nop()
    def md(self,fn,rs,rt):self.emit(R[rs]<<21|R[rt]<<16|fn,{25:'multu',27:'divu'}[fn],(rs,rt),(),rs=rs,rt=rt)
    def mf(self,rd):self.emit(R[rd]<<11|18,'mflo',(),(rd,),rd=rd)
    def finish(self,extern):
        labels=dict(extern,**self.labels)
        for idx,label in self.fix:
            row=self.rows[idx];target=labels[label];d=(target-row['pc']-4)//4
            require(-32768<=d<=32767,'Branch out of range');row['word']|=d&65535;row['target']=target
        return b''.join(struct.pack('<I',r['word']) for r in self.rows)

def added(start=CORE):
    a=Asm(start);checks=[]
    def eqreg(reg,value):
        a.li('v0',value);a.branch(5,reg,'v0','fallback');a.nop()
    def eqload(base,off,width,value,mask=None,name=''):
        # Safe independent constant setup fills load delay; all checks preserve s-regs.
        # A following known-row read may fill the preceding rejection delay slot.
        # On rejection it changes only dead v0; no caller-only read is hoisted.
        if (base in ('t3','t4','t5') and checks and checks[-1]['base']==base and len(a.rows)>=2 and
            a.rows[-1]['op']=='nop' and a.rows[-2]['op']=='bne' and
            a.fix[-1][1]=='fallback' and a.pc not in a.labels.values()):
            a.rows.pop()
        a.i({1:36,2:37,4:35}[width],'v0',base,off)
        a.li('v1',value)
        if mask is not None:
            if mask<=65535:a.i(12,'v0','v0',mask)
            else:
                # This candidate only needs a 24-bit pilot identity+level mask.
                require(mask==0xffffff,'Unsupported mask')
                a.shift(0,'v0','v0',8);a.shift(2,'v0','v0',8)
        a.branch(5,'v0','v1','fallback');a.nop()
        checks.append(dict(name=name,base=base,offset=off,width=width,value=value,mask=mask))
    a.label('guard')
    eqload('sp',0x404,4,0x80095284,name='saved_original_caller')
    # No caller-frame load or saved result-pointer load before the caller check.
    # The constant setup fills caller rejection's delay slot; it dereferences nothing.
    a.rows.pop()
    a.li('v0',62);a.branch(4,'fp','v0','enemy');a.nop()
    eqreg('fp',7);eqreg('s5',62);eqreg('s4',2)
    a.li('t0',0x8013c108);a.li('t1',2);a.li('a2',52200);a.li('a3',16435)
    a.jump('direction_ready')
    a.label('enemy');eqreg('s5',7);eqreg('s4',1)
    a.li('t0',0x8013c110);a.li('t1',3);a.li('a2',49400);a.li('a3',16830)
    a.label('direction_ready')
    a.i(35,'v0','sp',0x3ec);a.nop();a.branch(5,'v0','t0','fallback');a.nop()
    a.i(37,'v0','t0',0);a.nop();a.branch(5,'v0','t1','fallback');a.nop()
    # Diagnostic-only contract: half/linked, selected weapon ID, all identity/
    # level/stat/status/terrain/resource conditions are verified by a separate
    # before-call observer. They are intentionally not arbitrary-state guards.
    a.label('sfc')
    a.i(36,'t0','sp',0x379);a.i(36,'t1','sp',0x3a9)
    a.md(25,'a2','t0');a.mf('v0')
    a.li('s2',0x51eb851f)
    a.md(25,'a3','t1');a.mf('v1')
    a.r(43,'a0','v0','v1');a.branch(4,'a0','zero','divide_core');a.r(35,'s1','v0','v1')
    a.move('s1','zero')
    a.label('divide_core');a.li('a0',10000);a.md(27,'s1','a0');a.mf('s1');a.jump('tail')
    return a,checks

def original():
    p=private_file('inputs/ps1-original.exe');d=p.read_bytes();require(sha(d)==EXE_SHA,'EXE identity mismatch')
    load,n=struct.unpack_from('<II',d,24);require(d[:8]==b'PS-X EXE' and len(d)==2048+n,'EXE layout')
    return d,load

def relocate(words,oldstart,newstart,mapping):
    out=[];changes=[]
    for i,w in enumerate(words):
        old=oldstart+4*i;new=newstart+4*i;op=w>>26;target=None
        if op in (1,4,5,6,7):
            x=w&65535;x=x-65536 if x&32768 else x;target=old+4+4*x
            dest=mapping.get(target,target);delta=(dest-new-4)//4;require(-32768<=delta<=32767,'relocation overflow');nw=(w&0xffff0000)|(delta&65535)
        elif op in (2,3):
            target=((old+4)&0xf0000000)|((w&0x3ffffff)<<2);dest=mapping.get(target,target);nw=(w&0xfc000000)|(dest>>2&0x3ffffff)
        else:nw=w
        if nw!=w:changes.append(dict(original_pc=hex(old),candidate_pc=hex(new),target=hex(target),new_target=hex(dest)))
        out.append(nw)
    return b''.join(struct.pack('<I',w) for w in out),changes

def compactions():
    import importlib.util,sys
    path=Path(__file__).parent/'compaction/replacements.py'
    spec=importlib.util.spec_from_file_location('phase65_replacements',path);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m

def generate():
    d,load=original();get=lambda l,h:d[2048+l-load:2048+h-load]
    reps=compactions();by_start={b.start:b for b in reps.REPLACEMENTS}
    a0,unused=added();added_len=4*len(a0.rows)
    mapping={};layout=[];old=START;new=START;guard_start=None
    while old<END:
        if old==CORE:
            guard_start=new;layout.append(('added',None,new,added_len));new+=added_len
        mapping[old]=new
        if old in by_start:
            block=by_start[old];layout.append(('replace',block,new,block.size));old=block.end;new+=block.size
        else:
            layout.append(('retain',old,new,4));old+=4;new+=4
    # END is also the next original helper's actual entry; never relocate it.
    class Targets(dict):
        def __missing__(self,key):
            require(not START<=key<END,'Reference enters removed instruction: '+hex(key))
            return key
    targets=Targets(mapping);a,checks=added(guard_start)
    labels={'fallback':mapping[CORE],'tail':mapping[TAIL],**a.labels}
    added_bytes=a.finish(labels);out=[];relocations=[];self_blocks=[];retained=[]
    for kind,src,pc,size in layout:
        if kind=='added':data=added_bytes
        elif kind=='replace':
            words,changes=src.assemble(pc,targets);data=b''.join(struct.pack('<I',w) for w in words)
            relocations.extend(changes);self_blocks.append(dict(name=src.name,start=hex(pc),bytes=len(data),sha256=sha(data),original_start=hex(src.start),original_end=hex(src.end)))
        else:
            word=struct.unpack('<I',get(src,src+4))[0]
            # Fail closed on an original jump/branch into a removed interior.
            op=word>>26
            if op in (1,4,5,6,7):
                im=word&65535;im=im-65536 if im&32768 else im;targets[src+4+im*4]
            elif op in (2,3):targets[((src+4)&0xf0000000)|((word&0x3ffffff)<<2)]
            data,changes=relocate((word,),src,pc,targets);relocations.extend(changes);retained.append(src)
        require(len(data)==size,'Layout size changed');out.append(data)
    payload=b''.join(out);require(len(payload)==new-START,'Layout length mismatch')
    active_bytes=len(payload);padding=max(0,(END-START)-active_bytes);payload+=bytes(padding)
    return dict(payload=payload,active_bytes=active_bytes,padding_bytes=padding,asm=a,checks=checks,added_bytes=added_bytes,relocations=relocations,source_sha=sha(d),source_spans={n:dict(start=hex(l),end=hex(h),sha256=sha(get(l,h)),bytes=h-l) for n,l,h in [('builder',START,CORE),('fallback',CORE,TAIL),('tail',TAIL,END)]},labels=labels,compaction_saving=sum(b.saving for b in reps.REPLACEMENTS),self_blocks=self_blocks,retained_instruction_bytes=4*len(retained),mapping=mapping)

def summary():
    g=generate();a=g['asm'];size=len(g['payload']);return dict(schema_version=1,source_sha256=g['source_sha'],function_capacity=END-START,complete_candidate_bytes=size,active_candidate_bytes=g['active_bytes'],padding_bytes=g['padding_bytes'],excess_bytes=max(0,g['active_bytes']-(END-START)),remaining_bytes=max(0,(END-START)-g['active_bytes']),guard_bytes=a.labels['sfc']-a.start,sfc_core_bytes=a.pc-a.labels['sfc'],compaction_saving_bytes=g['compaction_saving'],compacted_builder_bytes=CORE-START-232,original_fallback_bytes=TAIL-CORE,compacted_tail_bytes=END-TAIL-12,original_instruction_bytes_retained=g['retained_instruction_bytes'],self_compaction_blocks=g['self_blocks'],full_candidate_sha256=sha(g['payload']),self_added_sha256=sha(g['added_bytes']),candidate_fits=size<=END-START,installable_candidate_emitted=False,native_execution_count=0,game_execution_count=0,generator_executes_original_words=False,source_spans=g['source_spans'],relocations=g['relocations'],raw_check_count=len(g['checks']),new_memory_stores=0,new_frame_bytes=0,new_persistent_state_bytes=0,constant_tables=0,labels={k:hex(v) for k,v in g['labels'].items()},scope='Fixed-input diagnostic-only in-memory candidate; no EXE/media patch emitted and no arbitrary-state profile safety claim')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--private-root');parser.add_argument('--repo-root');args=parser.parse_args()
    if args.private_root:os.environ['PHASE65_PRIVATE']=args.private_root
    if args.repo_root:os.environ['PHASE65_REPO']=args.repo_root
    print(json.dumps(summary(),indent=2))
