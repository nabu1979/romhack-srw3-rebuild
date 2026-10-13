#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded read-only R3000 encoding/CFG audit, never an instruction executor.

Only the nominated damage span and actual-caller prefix receive semantic
decoding. Other EXE words receive direct-target encoding recognition only.
No EXE, patch, native code, raw listing, RAM image or emulator is produced.
"""
import argparse
import hashlib
import json
import struct
import os
from collections import Counter, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ['PHASE65_PRIVATE'])/'inputs/ps1-original.exe' if os.environ.get('PHASE65_PRIVATE') else None
EVIDENCE = Path(os.environ['PHASE65_REPO'])/'analysis/sfc-ps1-rules/integration/gm-native-design/source-evidence.json' if os.environ.get('PHASE65_REPO') else None
EXPECTED_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
START, CORE, TAIL, END = 0x8007B598, 0x8007B994, 0x8007BACC, 0x8007BC0C
CALLER_START, CALLER_END = 0x8009510C, 0x80095284
REGS = 'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
CALLER_SAVED = set('at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 t8 t9 ra HI LO'.split())
CALL_ARGS = {
    0x8007B61C: {'a0','a1','a2'}, 0x8007B63C: {'a0','a1','a2'},
    0x8007B678: {'a0','a1'}, 0x8007B6B4: {'a0','a1'},
    0x8007B88C: {'a0','a1'}, 0x8007B940: {'a0','a1','a2','a3'},
    0x8007B970: {'a0','a1','a2','a3'}, 0x8007BAE0: {'a0'},
    0x8007BAEC: {'a0'},
}


def hx(n):
    return f'{n:08X}'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    # Deliberately not an assert: source gates also apply under python -O.
    if not condition:
        raise ValueError(message)


def signed16(value):
    return value - 0x10000 if value & 0x8000 else value


def direct(word, pc):
    """Recognize canonical MIPS-I direct transfers, including BCzF/BCzT.

    R3000 has no MIPS-II branch-likely instructions. Reserved BLEZ/BGTZ
    rt encodings and reserved REGIMM/COP condition encodings are excluded.
    This is not a classifier distinguishing instruction bytes from data.
    """
    op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
    if op in (2, 3):
        return ('jal' if op == 3 else 'j', ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2))
    kind = None
    if op in (4, 5):
        kind = 'beq' if op == 4 else 'bne'
    elif op in (6, 7) and rt == 0:
        kind = 'blez' if op == 6 else 'bgtz'
    elif op == 1 and rt in (0, 1, 16, 17):
        kind = {0:'bltz', 1:'bgez', 16:'bltzal', 17:'bgezal'}[rt]
    elif op in (16, 17, 18, 19) and rs == 8 and rt in (0, 1):
        kind = f'bc{op - 16}{"t" if rt else "f"}'
    if kind:
        return kind, (pc + 4 + (signed16(word & 0xFFFF) << 2)) & 0xFFFFFFFF
    return None


def decode(word, pc):
    """Register effects for this bounded span, not a MIPS interpreter."""
    op, rs, rt, rd, fn = word >> 26, (word >> 21) & 31, (word >> 16) & 31, (word >> 11) & 31, word & 63
    r, w, name, memory = set(), set(), None, None
    x, y, z = REGS[rs], REGS[rt], REGS[rd]
    d = direct(word, pc)
    if d:
        name, target = d
        if name == 'jal': w.add('ra')
        elif name not in ('j', 'jal'):
            if op in (4, 5): r.update((x, y))
            elif op in (1, 6, 7): r.add(x)
            if name in ('bltzal','bgezal'): w.add('ra')
    elif op == 0:
        if word == 0: name = 'nop'
        elif fn in (0,2,3): name = {0:'sll',2:'srl',3:'sra'}[fn]; r.add(y); w.add(z)
        elif fn in (4,6,7): name = {4:'sllv',6:'srlv',7:'srav'}[fn]; r.update((x,y)); w.add(z)
        elif fn in (8,9): name = 'jr' if fn == 8 else 'jalr'; r.add(x); w.update(() if fn == 8 else (z,))
        elif fn in (16,18): name = 'mfhi' if fn == 16 else 'mflo'; r.add('HI' if fn == 16 else 'LO'); w.add(z)
        elif fn in (17,19): name = 'mthi' if fn == 17 else 'mtlo'; r.add(x); w.add('HI' if fn == 17 else 'LO')
        elif fn in (24,25,26,27): name = {24:'mult',25:'multu',26:'div',27:'divu'}[fn]; r.update((x,y)); w.update(('HI','LO'))
        elif fn in (32,33,34,35,36,37,38,39,42,43):
            name = {32:'add',33:'addu',34:'sub',35:'subu',36:'and',37:'or',38:'xor',39:'nor',42:'slt',43:'sltu'}[fn]; r.update((x,y)); w.add(z)
    elif op in (8,9,10,11,12,13,14):
        name = {8:'addi',9:'addiu',10:'slti',11:'sltiu',12:'andi',13:'ori',14:'xori'}[op]; r.add(x); w.add(y)
    elif op == 15: name = 'lui'; w.add(y)
    elif op in (32,33,35,36,37,40,41,43):
        name = {32:'lb',33:'lh',35:'lw',36:'lbu',37:'lhu',40:'sb',41:'sh',43:'sw'}[op]
        load = op < 40
        r.add(x)
        (w if load else r).add(y)
        memory = dict(kind='read' if load else 'write', width={32:1,33:2,35:4,36:1,37:2,40:1,41:2,43:4}[op], base=x, offset=signed16(word&0xFFFF), register=y)
    require(name is not None, f'Unsupported semantic decoding in nominated span: {hx(pc)}')
    return dict(pc=pc, name=name, read=r-{'zero'}, write=w-{'zero'}, direct=d, memory=memory,
                indirect=name in ('jr','jalr'), load=bool(memory and memory['kind']=='read'))


def cfg(decoded, start=START, end=END):
    """Contextual delay-slot nodes; opaque JAL returns resume at pc+8.

    Nodes (pc, owner) execute one instruction; owner is the immediately
    preceding transfer whose delay slot this is. No original code executes.
    """
    graph, queue, seen = {}, deque([(start, None)]), set()
    while queue:
        node = queue.popleft()
        if node in seen: continue
        seen.add(node)
        pc, owner = node
        if not start <= pc < end: continue
        ins = decoded[pc]
        if owner is not None:
            prior = decoded[owner]
            require(not ins['direct'] and not ins['indirect'], f'Transfer in delay slot {hx(pc)}')
            if prior['name'] == 'jal': targets = [owner + 8]
            elif prior['name'] == 'j': targets = [prior['direct'][1]]
            elif prior['indirect']: targets = []
            else: targets = [prior['direct'][1], owner + 8]
            successors = [(x, None) for x in dict.fromkeys(targets)]
        elif ins['direct'] or ins['indirect']:
            successors = [(pc + 4, pc)]
        else: successors = [(pc + 4, None)]
        graph[node] = successors
        for nxt in successors:
            if start <= nxt[0] < end: queue.append(nxt)
    return graph


def live_in(decoded, graph):
    """May-read-before-write sets; external calls use an explicit ABI model.

    The source's absence of immediate load consumers is checked separately;
    therefore normal register def/use timing is equivalent for this query.
    Memory alias/effects of opaque helpers are intentionally not proved.
    """
    ins_live = {n:set() for n in graph}
    while True:
        changed = False
        for n, successors in reversed(list(graph.items())):
            ins = decoded[n[0]]
            after = set().union(*(ins_live.get(s,set()) for s in successors))
            if n[1] is not None and decoded[n[1]]['name'] == 'jal':
                after = CALL_ARGS[n[1]] | (after - CALLER_SAVED)
            before = ins['read'] | (after - ins['write'])
            if before != ins_live[n]: ins_live[n] = before; changed = True
        if not changed: return ins_live


def helper_paths(decoded, graph):
    memo = {}
    visiting = set()
    def walk(n):
        if n not in graph: return {()}
        if n in memo: return memo[n]
        require(n not in visiting, 'Cycle in bounded CFG: cannot enumerate helper paths')
        visiting.add(n)
        pc, owner = n
        prefix = ((pc,decoded[pc]['direct'][1]),) if owner is None and decoded[pc]['name']=='jal' else ()
        results = {prefix + p for successor in graph[n] for p in walk(successor)} if graph[n] else {prefix}
        visiting.remove(n); memo[n] = results
        return results
    return walk((START,None))


def scan_all(data, base, payload_size):
    refs = []
    for offset in range(0,len(data)-3,4):
        # Header bytes have no runtime address. The affine projection is used
        # solely to screen every file word; no result labels it loaded code.
        projection = (base + offset - 0x800) & 0xFFFFFFFF
        d = direct(struct.unpack_from('<I',data,offset)[0], projection)
        if d and START <= d[1] < END:
            mapped = 0x800 <= offset < 0x800 + payload_size
            refs.append(dict(file_offset=f'0x{offset:X}', source=hx(projection) if mapped else None,
                             mapped=mapped, kind=d[0], target=hx(d[1]), target_class='entry' if d[1]==START else 'interior',
                             source_class='inside_function' if mapped and START<=projection<END else 'outside_function' if mapped else 'unmapped_header_projection'))
    return refs


def audit():
    require(SOURCE is not None and EVIDENCE is not None,'Supply PHASE65_PRIVATE and PHASE65_REPO input roots')
    original = SOURCE.read_bytes()
    require(sha(original)==EXPECTED_SHA, 'Source EXE hash mismatch')
    require(original[:8]==b'PS-X EXE', 'Not a PS-X EXE')
    base, payload_size = struct.unpack_from('<II',original,0x18)
    require(len(original)==payload_size+0x800, 'Unexpected data beyond declared load payload')
    def span(a,b):
        require(base<=a<=b<=base+payload_size, 'Span outside load payload')
        return original[a-base+0x800:b-base+0x800]
    evidence = json.loads(EVIDENCE.read_text())
    spans = []
    for item in evidence['boundaries']:
        a,b = int(item['start'],16),int(item['end_exclusive'],16)
        require((START<=a<b<=END) or (a==CALLER_START and b==CALLER_END), 'Evidence requests unauthorized span')
        content = span(a,b)
        require(sha(content)==item['sha256'] and len(content)==item['bytes'], 'Bounded span pin mismatch')
        spans.append(dict(item))
    decoded = {p:decode(struct.unpack_from('<I',span(p,p+4))[0],p) for p in range(START,END,4)}
    caller = {p:decode(struct.unpack_from('<I',span(p,p+4))[0],p) for p in range(CALLER_START,CALLER_END,4)}
    refs = scan_all(original,base,payload_size)
    graph = cfg(decoded)
    full_live = live_in(decoded,graph)
    core_graph = cfg(decoded,CORE,TAIL)
    tail_graph = cfg(decoded,TAIL,END)
    core_live = live_in(decoded,core_graph)[(CORE,None)]
    tail_live = live_in(decoded,tail_graph)[(TAIL,None)]
    load_hazards = []
    for node, successors in graph.items():
        ins = decoded[node[0]]
        if ins['load']:
            for succ in successors:
                if succ in graph and ins['write'] & decoded[succ[0]]['read']:
                    load_hazards.append(dict(load=hx(node[0]),next=hx(succ[0]),register=sorted(ins['write']&decoded[succ[0]]['read'])))
    require(not load_hazards, 'Original immediate load consumer requires delayed dataflow analysis')
    transfer_records=[]
    for p,i in decoded.items():
        if i['direct'] or i['indirect']:
            record=dict(pc=hx(p),kind=i['name'],delay_slot=hx(p+4))
            if i['direct']:
                record['target']=hx(i['direct'][1]); record['target_inside_function']=START<=i['direct'][1]<END
                if i['name']!='j': record['continuation']=hx(p+8)
            else: record['target_registers']=sorted(i['read'])
            transfer_records.append(record)
    targets={int(r['target'],16) for r in refs if r['mapped']}
    delay_pcs={p+4 for p,i in decoded.items() if i['direct'] or i['indirect']}
    writes=[dict(pc=hx(p),**i['memory']) for p,i in decoded.items() if i['memory'] and i['memory']['kind']=='write']
    saved_slots={'s0':0x3E0,'s1':0x3E4,'s2':0x3E8,'s3':0x3EC,'s4':0x3F0,'s5':0x3F4,'s6':0x3F8,'s7':0x3FC,'fp':0x400,'ra':0x404}
    saved=[]
    for reg,offset in saved_slots.items():
        stores=[p for p,i in decoded.items() if i['memory']==dict(kind='write',width=4,base='sp',offset=offset,register=reg)]
        restores=[p for p,i in decoded.items() if i['memory']==dict(kind='read',width=4,base='sp',offset=offset,register=reg)]
        require(len(stores)==len(restores)==1, 'Saved register slot shape mismatch')
        saved.append(dict(register=reg,offset=f'0x{offset:X}',store=hx(stores[0]),restore=hx(restores[0])))
    old_core_writes=set().union(*(i['write'] for p,i in decoded.items() if CORE<=p<TAIL))
    core_memory=[dict(pc=hx(p),**i['memory']) for p,i in decoded.items() if CORE<=p<TAIL and i['memory']]
    tail_memory=[dict(pc=hx(p),**i['memory']) for p,i in decoded.items() if TAIL<=p<0x8007BBD8 and i['memory']]
    require(not any(i['kind']=='write' for i in core_memory), 'Unexpected old-core memory write')
    require([hx(p) for p,i in decoded.items() if i['indirect']]==['8007BC04'], 'Unexpected indirect transfer')
    require(caller[0x80095114]['write']=={'s3'} and caller[0x80095114]['read']=={'a0'}, 'Caller result pointer assignment changed')
    require([p for p,i in caller.items() if 's3' in i['write']]==[0x80095114], 'Caller s3 overwritten in prefix')
    require(caller[0x80095174]['memory']==dict(kind='write',width=1,base='sp',offset=0x1C8,register='t1'), 'Linked local store changed')
    require(caller[0x80095150]['memory']==dict(kind='read',width=1,base='sp',offset=0x218,register='t1'), 'Linked incoming argument read changed')
    require(caller[0x8009524C]['memory']==dict(kind='read',width=1,base='sp',offset=0x1C8,register='t1'), 'Linked local read changed')
    require(caller[0x8009527C]['direct']==('jal',START), 'Actual damage call changed')
    paths=helper_paths(decoded,graph)
    conclusions = {
        'external_direct_entry_encoding_count':sum(r['source_class']=='outside_function' and r['target_class']=='entry' for r in refs),
        'external_direct_interior_encoding_count':sum(r['source_class']=='outside_function' and r['target_class']=='interior' for r in refs),
        'internal_direct_encoding_count':sum(r['source_class']=='inside_function' for r in refs),
        'indirect_call_count_inside_function':sum(i['name']=='jalr' for i in decoded.values()),
        'indirect_return_count_inside_function':sum(i['name']=='jr' for i in decoded.values()),
        'core_live_in_direct_computation':sorted(core_live),
        'core_live_through_to_tail_under_explicit_call_ABI':sorted(full_live[(CORE,None)]),
        'tail_live_in_under_explicit_call_ABI':sorted(tail_live),
        'proposed_guard_scratch_dead_at_core_entry':sorted({'v0','v1','a0','t0','t1'}-full_live[(CORE,None)]),
        'function_reconstruction_safe':None,
        'native_fallback_equivalence_proven':False,
    }
    require(conclusions['external_direct_entry_encoding_count']==5 and conclusions['external_direct_interior_encoding_count']==0 and conclusions['internal_direct_encoding_count']==33, 'Unexpected direct reference counts')
    require(core_live=={'s0','s3','s7','sp'}, 'Unexpected old core live-in set')
    require(full_live[(CORE,None)]=={'s0','s3','s4','s5','s7','fp','sp'}, 'Unexpected core/tail live-in set')
    require(tail_live=={'s1','s2','s3','s4','s5','fp','sp'}, 'Unexpected tail live-in set')
    require(set(decoded)=={n[0] for n in graph}, 'Some bounded instructions not structurally reachable')
    require(not targets&delay_pcs, 'Direct reference to a transfer delay slot')
    require(sha(SOURCE.read_bytes())==EXPECTED_SHA, 'Source modified during audit')
    return dict(
        schema_version=1,kind='BOUNDED_READ_ONLY_STATIC_ENCODING_AND_CFG_AUDIT',
        source=dict(path='private/inputs/ps1-original.exe',sha256=EXPECTED_SHA,unchanged=True,bytes=len(original),load_address=hx(base),load_payload_bytes=payload_size,source_words_decoded_directly=413,external_listing_required=False),
        boundaries=spans,
        scope=dict(semantic_decoding=['[8007B598,8007BC0C)','[8009510C,80095284)'],whole_exe_operation='direct-target encoding recognition only',native_execution_count=0,new_native_bytes_emitted=False,patch_generated=False,unknown_RAM_search=False,other_helper_bodies_read=False),
        conclusions=conclusions,
        direct_encoding_scan=dict(total_file_aligned_words=len(original)//4,mapped_payload_words=payload_size//4,nonloaded_header_words=0x800//4,trailing_bytes=len(original)%4,all_match_count=len(refs),references=refs,
            method='Canonical MIPS-I J/JAL, BEQ/BNE, BLEZ/BGTZ, BLTZ/BGEZ/BLTZAL/BGEZAL and BC0..3F/T. Each mapped aligned word is treated as a candidate regardless of code/data. File header words are screened with the load-address affine projection but have no runtime address; none match.',
            limitations=['Not a reachability proof or exhaustive caller proof. Data may encode apparent transfers.','Computed targets, function pointers, dynamically generated/loaded code, other files and indirect-entry aliases are not excluded.','Unmapped header branch projections have no execution meaning.']),
        cfg=dict(model='MIPS-I delayed transfers; two successors for conditional branches; opaque calls assumed to return at pc+8; JR ra exits',
            instruction_count=len(decoded),reachable_instruction_count=len({n[0] for n in graph}),delay_context_node_count=sum(n[1] is not None for n in graph),conditional_branch_count=sum(i['direct'] is not None and i['name'] not in ('j','jal') for i in decoded.values()),
            direct_jump_count=sum(i['name']=='j' for i in decoded.values()),direct_external_call_count=sum(i['name']=='jal' for i in decoded.values()),indirect_transfers=[r for r in transfer_records if r['kind'] in ('jr','jalr')],
            transfers=transfer_records,direct_target_to_delay_slot_count=len(targets&delay_pcs),immediate_load_consumers=load_hazards,
            loop_free_under_this_model=True,structural_paths_not_runtime_reachability=True),
        helpers=dict(bodies_not_inspected=True,path_variants=[dict(calls=[dict(pc=hx(pc),target=hx(t)) for pc,t in path]) for path in sorted(paths)],
            order='800B627C twice, 800B3E90 twice, optionally 800697BC, 8007BC0C twice, then 800B3E88 twice. Preserve call count/order and supplied arguments, including both delay-slot arguments and possible global effects.',
            ABI_assumption='Opaque calls preserve s0..s7, fp, sp, gp per existing call contract, and may clobber standard caller-saved registers and HI/LO. Argument-use sets are declared call-site contracts; helper bodies and their memory effects were not independently audited.',
            declared_argument_use={hx(p):sorted(v) for p,v in CALL_ARGS.items()}),
        liveness=dict(method='Fixed-point may-read-before-write register dataflow on delay-context CFG, with explicit opaque-call ABI. Immediate load consumers checked absent before applying ordinary def/use.',
            core_entry=hx(CORE),core_exit=hx(TAIL),old_core_reads_before_write=sorted(core_live),core_entry_plus_downstream_tail=sorted(full_live[(CORE,None)]),
            old_core_clobbers=sorted(old_core_writes),old_core_memory_reads=core_memory,old_core_memory_writes=0,
            tail_entry_reads_before_write=sorted(tail_live),tail_entry_required_outputs=dict(s1='selected nonnegative core damage',s2='0x51EB851F'),tail_memory_reads_before_epilogue=tail_memory,
            preserve_contract='Until final SFC selection, preserve the original PS1 fallback inputs, prepared memory and conservative s0/s1/s2/s3..s7/fp/sp/gp contract. SFC core must establish s1 and s2, preserve all tail inputs and saved slots, and retain ordinary restore/return.',
            preserved_registers_not_directly_read=['gp','s6'],
            candidate_guard_not_audited=True,complete_candidate_liveness_verified=False,
            limitations=['This verifies the original boundary contract, not a candidate guard or reconstructed implementation.','No helper memory-alias proof. Original saved slots are written once directly, but opaque helpers must retain their existing ABI and memory contract.','Signed multiply/HI/LO, load delay, branch delay, division rounding, exception behavior and helper timing must be separately preserved by a candidate.']),
        frame=dict(bytes=0x408,allocation_pc='8007B598',deallocation_pc='8007BC00',saved_register_slots=saved,direct_memory_writes=writes,
            half_flag=dict(store='8007B5E0',offset='0x3D8',source='original a0 & 0x80',tail_read='8007BACC'),
            builder_results=dict(attacker='sp+0x10',defender='sp+0x1C0',attacker_pilot='sp+0x370',defender_pilot='sp+0x3A0',attack_factor_byte='sp+0x3D0',defense_factor_byte='sp+0x3D1'),
            saved_ra=dict(offset='0x404',store='8007B5C0',restore='8007BBD8',actual_value='80095284',current_ra_not_caller_identity=True),
            saved_original_s3=dict(offset='0x3EC',store='8007B5D0',restore='8007BBF0',current_s3_at_core='sp+0x10+20*(s4&0xFF); selected weapon-relative pointer')),
        caller_provenance=dict(prefix_only=True,frame_bytes=0x1F8,
            result_pointer=dict(source='caller incoming a0',assignment='80095114: s3 = a0',s3_assignment_count_in_prefix=1,hit_store='80095218: u16(s3+0) |= 0x02',critical_call='80095224',critical_store='80095244: bit0x04 replaced from critical result before damage call',callee_saved_location='sp+0x3EC',helper_preservation_is_ABI_assumption=True),
            linked=dict(incoming_read='80095150: u8(caller_sp+0x218), equivalent to pre-prologue sp+0x20',local_store='80095174: u8(caller_sp+0x1C8)',local_read='8009524C',comparison='80095254 compares linked byte with 0xFF',linked_branch_delay='80095260 sets a1|0x80 only on the non-FF path',unlinked='80095264 masks a1 to 0xFF',callee_relative_offset='0x5D0',offset_equation='0x408 + 0x1C8 = 0x5D0'),
            call=dict(pc='8009527C',target='8007B598',delay='80095280',return_address='80095284'),
            safe_dereference_preconditions=['Read callee saved ra at sp+0x404 first; require 80095284.','Require supported pair/slot/profile and exact expected saved s3 result pointer before result dereference.','Only this authenticated actual-caller path may read caller-local sp+0x5D0.','Then require half=0, linked=0xFF and resolved result flags 2 or 3; do not infer future special-helper neutrality.'],
            fixed_result_addresses='8013C110 for 62->7/slot1 and 8013C108 for 7->62/slot2 are imported design/live evidence, not independently established by this bounded prefix.',
            scope_limit='Prefix contains an out-of-range branch to another caller path, left opaque. Caller suffix, helper internals and actual runtime path are outside this audit.'),
        verification=dict(pinned_source_and_spans=True,listing_match=True,register_sets_checked=True,direct_counts_checked=True,source_hash_after_audit=EXPECTED_SHA,python_optimized_compatible=True),
    )


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='Write only entry-audit/audit.json; default prints JSON')
    args=parser.parse_args()
    result=audit()
    text=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.write:
        (HERE/'audit.json').write_text(text)
        print(json.dumps(result['conclusions'],ensure_ascii=False,indent=2))
    else: print(text,end='')


if __name__=='__main__':
    main()
