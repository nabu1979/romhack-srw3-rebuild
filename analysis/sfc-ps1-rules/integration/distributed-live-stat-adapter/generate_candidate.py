# SPDX-License-Identifier: MIT
"""Single distributed-guard diagnostic layout, in-memory only. No patch writer.

The early profile checks assume those raw fields stay unchanged through the
original builders. This is an explicit finite host assumption, not native proof.
A future native diagnostic requires post-builder observation and stop on mismatch.
"""
from pathlib import Path
import importlib.util,os,struct,sys,json
HERE=Path(__file__).resolve().parent

def load_module(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m

def require(x,m):
    if not x:raise ValueError(m)

require(bool(os.environ.get('PHASE65_REPO')),'Set PHASE65_REPO')
OLD=Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/gm-diagnostic-gate'
base=load_module(OLD/'generate_candidate.py','distributed_base')
for name in ('START','CORE','TAIL','END','EXE_SHA','RAM_SHA','R','REGS','Asm','sha','original','private_file','repo_file','relocate'):
    globals()[name]=getattr(base,name)
stats=load_module(HERE/'source_stats.py','distributed_source_stats')
FAIL=4

def source_bundle():
    b=stats.derive_source_stats(private_file('inputs/sfc-original.sfc').read_bytes(),private_file('inputs/ps1-original.exe').read_bytes())
    table=bytearray()
    for actor in b['actors']:
        for row in actor['rows']:
            require(row['weapon_percent']==100,'Unsupported source specialization')
            attack=(10*row['attack_byte']+row['weapon_base_power'])*row['joint_percent']
            defense=row['defense_value']*row['joint_percent']
            require(0<=attack<65536 and 0<=defense<65536,'Prepared numerator width overflow')
            table.extend(struct.pack('<HH',attack,defense))
    return stats,b,bytes(table)

class Guard:
    def __init__(self,start,target):self.a=Asm(start);self.target=target
    def eqreg(self,reg,value):
        a=self.a;a.li('v0',value);a.branch(5,reg,'v0',self.target);a.nop()
    def eqload(self,reg,off,width,value,mask=None):
        a=self.a;a.i({1:36,2:37,4:35}[width],'v0',reg,off);a.li('v1',value)
        if mask is not None:a.i(12,'v0','v0',mask)
        a.branch(5,'v0','v1',self.target);a.nop()

# Injection before original B614: v0 already contains the original UNIT_WORK base.
def initial_guard(start):
    g=Guard(start,'initial_continue');a=g.a
    a.move('t3','v0');a.li('s6',FAIL)
    g.eqload('sp',0x404,4,0x80095284)
    a.li('v0',62);a.branch(4,'fp','v0','initial_enemy');a.nop()
    g.eqreg('fp',7);g.eqreg('s5',62);g.eqreg('s4',2)
    a.li('t0',0x8013c108);a.li('t1',2);a.jump('initial_direction')
    a.label('initial_enemy');g.eqreg('s5',7);g.eqreg('s4',1)
    a.li('t0',0x8013c110);a.li('t1',3)
    a.label('initial_direction')
    a.i(35,'v0','sp',0x3ec);a.nop();a.branch(5,'v0','t0','initial_continue');a.nop()
    g.eqload('sp',0x3d8,1,0);g.eqload('sp',0x5d0,1,255)
    a.i(37,'v0','t0',0);a.nop();a.branch(5,'v0','t1','initial_continue');a.nop()
    for off,word in [(62*16,0x2b161303),(7*16,0x0f091403)]:
        g.eqload('t3',off,4,word);g.eqload('t3',off+8,4,65535)
    a.move('s6','zero')
    a.label('initial_continue');a.move('v0','t3')
    return a

# Inserted inside the existing attacker pilot-scheduling compaction, after the
# original robot-base load settles. v1 is the live base; a1 is native row*30.
def robot_guard(start):
    g=Guard(start,'profile_fail');a=g.a
    a.move('t4','v1');a.i(12,'t0','s6',FAIL)
    a.branch(5,'t0','zero','profile_continue');a.nop()
    a.li('t0',0x80140000);a.i(35,'t5','t0',0xbd38-65536)
    for r,p,row,rid,pid,flags,level_shift,actor_index in [(22*30,22*12,22,224,322,8,6,4),(9*30,9*12,9,211,170,1,3,0)]:
        if r%4==0:g.eqload('t4',r,4,rid|(flags<<16))
        else:g.eqload('t4',r,2,rid);g.eqload('t4',r+2,2,flags)
        a.i(37,'v0','t4',r+4);a.i(36,'v1','t4',r+6)
        a.i(37,'t0','t4',r+18);a.i(12,'v1','v1',1)
        a.r(37,'v0','v0','v1');a.i(37,'v1','t4',r+20)
        a.r(37,'v0','v0','t0');a.r(37,'v0','v0','v1')
        a.branch(5,'v0','zero','profile_fail');a.nop()
        g.eqload('t4',r+16,2,0xff00|row);g.eqload('t5',p,2,pid)
        a.i(36,'t0','t5',p+2);a.li('v1',4)
        a.i(9,'t0','t0',-1);a.r(43,'v0','t0','v1')
        a.branch(4,'v0','zero','profile_fail');a.nop()
        if actor_index:a.i(13,'t0','t0',actor_index)
        a.shift(0,'t0','t0',level_shift);a.r(37,'s6','s6','t0')
    a.jump('profile_continue')
    a.label('profile_fail');a.i(13,'s6','s6',FAIL)
    a.label('profile_continue');a.move('v1','t4')
    return a

def final_guard(start,table):
    g=Guard(start,'fallback');a=g.a
    a.label('guard');a.i(12,'v0','s6',FAIL);a.branch(5,'v0','zero','fallback');a.nop()
    g.eqreg('s1',24);g.eqreg('s7',100)
    a.li('t0',table)
    a.shift(2,'t6','s6',1);a.i(12,'t6','t6',28);a.r(33,'t6','t6','t0')
    a.shift(2,'t7','s6',4);a.i(12,'t7','t7',28);a.r(33,'t7','t7','t0')
    # Morale remains sampled after all builders; only profile/level checks move.
    a.li('t0',0x80140000);a.i(35,'t5','t0',0xbd38-65536);a.li('v1',201)
    a.i(36,'t8','t5',9*12+9);a.i(36,'t9','t5',22*12+9)
    a.r(43,'v0','t8','v1');a.branch(4,'v0','zero','fallback');a.nop()
    a.r(43,'v0','t9','v1');a.branch(4,'v0','zero','fallback');a.nop()
    a.li('v0',62);a.branch(4,'fp','v0','final_enemy');a.nop()
    a.move('a0','t6');a.move('a1','t7');a.move('a2','t8');a.move('a3','t9');a.li('t2',784);a.jump('final_prepared')
    a.label('final_enemy');a.move('a0','t7');a.move('a1','t6');a.move('a2','t9');a.move('a3','t8');a.li('t2',825)
    a.label('final_prepared')
    a.i(37,'v0','s3',44);a.nop();a.branch(5,'v0','t2','fallback');a.nop()
    a.i(36,'v0','sp',0x379);a.i(36,'v1','sp',0x3a9)
    a.branch(5,'v0','a2','fallback');a.nop();a.branch(5,'v1','a3','fallback');a.nop()
    a.label('sfc');a.i(37,'t0','a0',0);a.i(37,'t1','a1',2)
    a.md(25,'t0','a2');a.mf('v0');a.li('s2',0x51eb851f)
    a.md(25,'t1','a3');a.mf('v1')
    a.r(43,'t0','v0','v1');a.branch(4,'t0','zero','divide_core');a.r(35,'s1','v0','v1')
    a.move('s1','zero');a.label('divide_core');a.li('t0',10000);a.md(27,'s1','t0');a.mf('s1');a.jump('tail')
    return a

class EmbeddedGuardBlock:
    def __init__(self,original,rep):
        self.original,self.rep=original,rep
        self.name='attacker_pilot_schedule_with_distributed_profile';self.start=original.start;self.end=original.end
        self.guard_size=len(robot_guard(0).rows)*4
        self.size=original.size+self.guard_size
    @property
    def saving(self):return self.end-self.start-self.size
    def assemble(self,pc,targets):
        before=self.rep.Replacement('before',0,0,self.original.nodes[:9],'')
        after=self.rep.Replacement('after',0,0,self.original.nodes[9:],'')
        w1,c1=before.assemble(pc,targets);a=robot_guard(pc+len(w1)*4)
        data=a.finish({});w2,c2=after.assemble(a.pc,targets)
        return w1+list(struct.unpack('<%dI'%(len(data)//4),data))+w2,c1+c2

def replacements():
    rep=base.compactions();out=[]
    for b in rep.REPLACEMENTS:
        if b.name=='attacker_pilot_load_schedule':out.append(EmbeddedGuardBlock(b,rep))
        elif b.name=='terrain_adaptation_shared':
            nodes=[]
            for n in b.nodes:
                nodes.append(n)
                if n==('andi','v0','v0',15):
                    nodes.extend([('xori','t0','v0',9),('sltu','t0','zero','t0'),('sll','t0','t0',2),('addu','t0','t0','zero')])
                    # Encode OR in a separately supported self replacement below.
                    nodes[-1]=('merge_failure',)
            class ModeBlock(rep.Replacement):
                def assemble(self,pc,original_targets=None):
                    # Replace pseudo OR with a same-width harmless supported
                    # instruction for ordinary assembler layout, then encode OR.
                    transformed=tuple(('addu','s6','s6','t0') if n==('merge_failure',) else n for n in self.nodes)
                    temp=rep.Replacement(self.name,self.start,self.end,transformed,self.condition)
                    words,changes=temp.assemble(pc,original_targets)
                    pos=0
                    for n in self.nodes:
                        if n[0]=='label':continue
                        if n==('merge_failure',):words[pos]=R['s6']<<21|R['t0']<<16|R['s6']<<11|37
                        pos+=1
                    return words,changes
            out.append(ModeBlock(b.name+'_mode_guard',b.start,b.end,tuple(nodes),b.condition))
        else:out.append(b)
    class RawBlock:
        def __init__(self,name,start,end,words):self.name,self.start,self.end,self.words=name,start,end,words;self.size=len(words)*4
        @property
        def saving(self):return self.end-self.start-self.size
        def assemble(self,pc,targets):return self.words,[]
    a=Asm(0);a.i(12,'v0','v0',3);a.r(37,'s6','s6','v0')
    out.append(RawBlock('native_movement_into_accumulator',0x8007b714,0x8007b718,[r['word'] for r in a.rows]))
    a=Asm(0);a.i(12,'a2','s6',3)
    out.append(RawBlock('native_movement_helper_argument',0x8007b93c,0x8007b940,[r['word'] for r in a.rows]))
    return out

def generate():
    module,bundle,table=source_bundle();d,load=original();by_start={b.start:b for b in replacements()}
    initial_size=len(initial_guard(0).rows)*4
    final_size=len(final_guard(0,0x80000000).rows)*4
    mapping={};layout=[];old=START;new=START
    while old<END:
        if old==0x8007b614:layout.append(('initial',None,new,initial_size));new+=initial_size
        if old==CORE:layout.append(('final',None,new,final_size));new+=final_size
        mapping[old]=new
        if old in by_start:
            b=by_start[old];layout.append(('replace',b,new,b.size));old=b.end;new+=b.size
        else:layout.append(('retain',old,new,4));old+=4;new+=4
    class Targets(dict):
        def __missing__(self,key):require(not START<=key<END,'Removed interior target '+hex(key));return key
    targets=Targets(mapping);table_address=new;out=[];changes=[];blocks=[];all_added=[];final=None;initial=None;robot=None
    for kind,src,pc,size in layout:
        if kind in ('initial','final'):
            a=initial_guard(pc) if kind=='initial' else final_guard(pc,table_address)
            data=a.finish({'fallback':mapping[CORE],'tail':mapping[TAIL]});all_added+=a.rows
            if kind=='final':final=a
            else:initial=a
        elif kind=='replace':
            words,cs=src.assemble(pc,targets);data=b''.join(struct.pack('<I',w) for w in words);changes+=cs
            blocks.append(dict(name=src.name,bytes=len(data),start=hex(pc),original_start=hex(src.start),original_end=hex(src.end)))
            if isinstance(src,EmbeddedGuardBlock):
                robot=robot_guard(pc+36);robot.finish({});all_added+=robot.rows
        else:
            word=struct.unpack_from('<I',d,src-load+2048)[0]
            # Validate relocation lookup so no reference silently targets removed code.
            if word>>26 in (1,4,5,6,7):
                im=word&65535;im=im-65536 if im&32768 else im;targets[src+4+im*4]
            elif word>>26 in (2,3):targets[((src+4)&0xf0000000)|((word&0x3ffffff)<<2)]
            data,cs=relocate((word,),src,pc,targets);changes+=cs
        require(len(data)==size,'Changed emitted size');out.append(data)
    code=b''.join(out);require(len(code)==new-START,'Code size mismatch')
    payload=code+table;active=len(payload);padding=max(0,END-START-active);payload+=bytes(padding)
    return dict(payload=payload,code_bytes=len(code),table_bytes=table,table_address=table_address,active_bytes=active,padding_bytes=padding,
        asm=final,initial_asm=initial,robot_asm=robot,added_rows=all_added,source_bundle=bundle,source_sha=sha(d),mapping=mapping,
        labels={'fallback':mapping[CORE],'tail':mapping[TAIL],**final.labels},blocks=blocks,relocations=changes)

def summary():
    g=generate();return dict(schema_version=1,status='HOST_ONLY_CAPACITY_PENDING' if g['active_bytes']<=END-START else 'FAIL_CAPACITY',
        code_bytes=g['code_bytes'],data_bytes=len(g['table_bytes']),complete_candidate_bytes=g['active_bytes'],capacity_bytes=END-START,
        excess_bytes=max(0,g['active_bytes']-(END-START)),initial_guard_bytes=len(g['initial_asm'].rows)*4,
        distributed_robot_pilot_guard_bytes=len(g['robot_asm'].rows)*4,mode_guard_added_bytes=16,movement_accumulator_added_bytes=4,
        final_guard_lookup_bytes=g['asm'].labels['sfc']-g['asm'].start,sfc_core_bytes=g['asm'].pc-g['asm'].labels['sfc'],
        unchanged_base_compacted_bytes=1408,candidate_sha256=sha(g['payload']),new_stores=0,new_frame_bytes=0,new_persistent_state_bytes=0,
        temporary_hold='existing saved s6: native low2bits, failure mask4, GM level-index bits3..5, enemy level-index bits6..8',
        profile_sampling='unit profile before robot helpers; robot/pilot identity and level before pilot helpers; mode at original read; morale after builders',
        temporal_assumption='early-validated raw fields remain unchanged through builders; future native must observe and stop on mismatch',
        original_helper_order_and_stores_required=True,native_runs=0,media_emitted=False,installable_candidate_emitted=False,
        original_fallback_bytes=312,source_sha256=g['source_sha'],blocks=g['blocks'])

if __name__=='__main__':print(json.dumps(summary(),indent=2))
