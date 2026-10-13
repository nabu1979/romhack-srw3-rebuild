# SPDX-License-Identifier: MIT
"""Standalone two-span post-builder adapter, assembled for host measurement only.

No EXE, media, native patch or physical memory writer is provided. The proposed
owner explicitly reserves the original heap head; runtime lifetime remains unproved.
"""
from pathlib import Path
import copy,hashlib,importlib.util,json,os,struct,sys
HERE=Path(__file__).resolve().parent

def require(x,m):
    if not x:raise ValueError(m)

def load_module(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m

require(bool(os.environ.get('PHASE65_REPO')),'Set PHASE65_REPO')
INTEGRATION=Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration'
OLD=INTEGRATION/'gm-diagnostic-gate'
conservative=load_module(INTEGRATION/'live-stat-adapter/generate_candidate.py','split_conservative_generator')
base=conservative.base
for name in ('START','CORE','TAIL','END','EXE_SHA','RAM_SHA','R','REGS','Asm','sha','original','private_file','repo_file','relocate'):
    globals()[name]=getattr(base,name)
EXTERNAL_START=0x8015d974
EXTERNAL_RESERVATION=832
EXTERNAL_END=EXTERNAL_START+EXTERNAL_RESERVATION
KNOWN_COPY_START=0x8015e6ac
KNOWN_COPY_END=0x801606ac
GUARD_BYTES=764
CORE_BYTES=124
EXTERNAL_CODE_BYTES=GUARD_BYTES+16
TABLE_ADDRESS=EXTERNAL_START+EXTERNAL_CODE_BYTES


def jump_word(pc,target):
    require(type(pc) is int and type(target) is int and 0<=pc<=0xffffffff and 0<=target<=0xffffffff,'J address must be uint32')
    require((pc|target)&3==0,'J requires word alignment')
    require((pc+4)&0xf0000000==target&0xf0000000,'J target outside PC+4 256-MiB region')
    return 2<<26|((target>>2)&0x3ffffff)


def emit_jump(a,target):
    a.emit(jump_word(a.pc,target),'j',(),(),target=target)
    a.nop()


def slice_asm(source,lo,hi,destination):
    require(lo%4==0 and hi%4==0 and source.start<=lo<hi<=source.pc,'Bad assembly slice')
    first=(lo-source.start)//4;last=(hi-source.start)//4
    a=Asm(destination);delta=destination-lo
    a.rows=copy.deepcopy(source.rows[first:last])
    for row in a.rows:row['pc']+=delta
    a.labels={name:pc+delta for name,pc in source.labels.items() if lo<=pc<hi}
    a.fix=[(index-first,label) for index,label in source.fix if first<=index<last]
    return a


def generate():
    source_module,bundle,raw_table=conservative.source_bundle()
    require(len(raw_table)==38,'Prepared table changed')
    require(all(r['weapon_percent']==100 for a in bundle['actors'] for r in a['rows']),'Unsupported source specialization')
    table=raw_table+bytes(2)
    d,load=original();blocks=base.compactions().REPLACEMENTS;by_start={b.start:b for b in blocks}
    mapping={};layout=[];old=START;new=START;bridge_pc=core_pc=None
    while old<END:
        if old==CORE:
            bridge_pc=new;layout.append(('bridge',None,new,8));new+=8
            core_pc=new;layout.append(('sfc_core',None,new,CORE_BYTES));new+=CORE_BYTES
        mapping[old]=new
        if old in by_start:
            b=by_start[old];layout.append(('replace',b,new,b.size));old=b.end;new+=b.size
        else:layout.append(('retain',old,new,4));old+=4;new+=4
    class Targets(dict):
        def __missing__(self,key):require(not START<=key<END,'Removed interior reference '+hex(key));return key
    targets=Targets(mapping)
    original_added,checks=conservative.make_added(EXTERNAL_START,TABLE_ADDRESS)
    require(original_added.labels['sfc']-EXTERNAL_START==GUARD_BYTES and original_added.pc-original_added.labels['sfc']==CORE_BYTES,'Conservative component size changed')
    guard=slice_asm(original_added,EXTERNAL_START,original_added.labels['sfc'],EXTERNAL_START)
    core=slice_asm(original_added,original_added.labels['sfc'],original_added.pc,core_pc)
    accept_pc=guard.pc;emit_jump(guard,core_pc)
    reject_pc=guard.pc;guard.label('reject_thunk');emit_jump(guard,mapping[CORE])
    require(guard.pc==TABLE_ADDRESS,'Guard/data boundary differs')
    # All conditional rejects remain local; the distant transfer is true opcode J.
    guard_bytes=guard.finish({'fallback':reject_pc})
    core_bytes=core.finish({'tail':mapping[TAIL]})
    bridge=Asm(bridge_pc);emit_jump(bridge,EXTERNAL_START);bridge_bytes=bridge.finish({})
    out=[];changes=[];self_blocks=[]
    for kind,src,pc,size in layout:
        if kind=='bridge':data=bridge_bytes
        elif kind=='sfc_core':data=core_bytes
        elif kind=='replace':
            words,cs=src.assemble(pc,targets);data=b''.join(struct.pack('<I',w) for w in words);changes+=cs
            self_blocks.append(dict(name=src.name,start=hex(pc),bytes=len(data),original_start=hex(src.start),original_end=hex(src.end)))
        else:
            word=struct.unpack_from('<I',d,src-load+2048)[0]
            if word>>26 in (1,4,5,6,7):
                im=word&65535;im=im-65536 if im&32768 else im;targets[src+4+im*4]
            elif word>>26 in (2,3):targets[((src+4)&0xf0000000)|((word&0x3ffffff)<<2)]
            data,cs=relocate((word,),src,pc,targets);changes+=cs
        require(len(data)==size,'Changed component size');out.append(data)
    function_code=b''.join(out);require(len(function_code)==new-START,'Function layout mismatch')
    require(len(function_code)<=END-START,'Original function capacity exceeded')
    external=guard_bytes+table;require(len(external)<=EXTERNAL_RESERVATION,'Proposed external reservation exceeded')
    spans=[dict(name='original_function',start=START,active_bytes=len(function_code),code_bytes=len(function_code),data_bytes=0,
                reserved_bytes=END-START,payload=function_code+bytes(END-START-len(function_code))),
           dict(name='post_builder_guard_and_table',start=EXTERNAL_START,active_bytes=len(external),code_bytes=len(guard_bytes),data_bytes=len(table),
                reserved_bytes=EXTERNAL_RESERVATION,payload=external+bytes(EXTERNAL_RESERVATION-len(external)))]
    code={}
    for span in spans:
        for i,w in enumerate(struct.unpack('<%dI'%(span['code_bytes']//4),span['payload'][:span['code_bytes']])):
            pc=span['start']+i*4;require(pc not in code,'Overlapping code spans');code[pc]=w
    signature=hashlib.sha256()
    for span in spans:signature.update(struct.pack('<II',span['start'],span['reserved_bytes']));signature.update(span['payload'])
    return dict(spans=spans,code=code,mapping=mapping,guard_asm=guard,core_asm=core,bridge_asm=bridge,
        source_bundle=bundle,source_sha=sha(d),table_bytes=table,table_address=TABLE_ADDRESS,
        labels=dict(guard=EXTERNAL_START,sfc=core_pc,fallback=mapping[CORE],tail=mapping[TAIL],bridge=bridge_pc,accept_thunk=accept_pc,reject_thunk=reject_pc),
        checks=checks,relocations=changes,self_blocks=self_blocks,layout_digest=signature.hexdigest())


def summary():
    g=generate();span_rows=[]
    for s in g['spans']:
        span_rows.append({k:hex(v) if k=='start' else v for k,v in s.items() if k!='payload'}|{'end_exclusive':hex(s['start']+s['reserved_bytes']),'sha256':sha(s['payload']),'padding_bytes':s['reserved_bytes']-s['active_bytes']})
    return dict(schema_version=1,status='STANDALONE_ASSEMBLED_HOST_ONLY_NATIVE_BLOCKED',spans=span_rows,
        total_active_bytes=sum(s['active_bytes'] for s in g['spans']),total_reserved_bytes=sum(s['reserved_bytes'] for s in g['spans']),
        unchanged_compacted_builder_fallback_tail_bytes=1408,in_function_transfer_bytes=8,sfc_core_bytes=124,
        external_guard_bytes=764,external_exit_transfer_bytes=16,external_table_bytes=40,
        layout_digest=g['layout_digest'],labels={k:hex(v) for k,v in g['labels'].items()},table_address=hex(TABLE_ADDRESS),
        new_stack_bytes=0,new_stores=0,new_persistent_state_bytes=0,far_transfers_use_opcode_j=True,
        contiguous_padding_bridge_emitted=False,guard_sampling='after all original builders',
        known_fixed_copy_arithmetic=dict(begin=hex(KNOWN_COPY_START),end_exclusive=hex(KNOWN_COPY_END),proposed_owner_end=hex(EXTERNAL_END),gap_bytes=KNOWN_COPY_START-EXTERNAL_END,overlap_bytes=0),
        ownership_safety_proved=False,loader_media_lba_proved=False,proposal_addresses_are_write_permission=False,
        native_runs=0,media_created=False,exe_or_patch_emitted=False,source_sha256=g['source_sha'])

if __name__=='__main__':print(json.dumps(summary(),indent=2))
