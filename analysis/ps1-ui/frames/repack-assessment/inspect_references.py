# SPDX-License-Identifier: MIT
"""Bounded original-image reference patterns and known-path instruction gates.

This is not whole-program pointer analysis. It does not remove record prefixes.
"""
import argparse
import json
import struct
from pathlib import Path
from assess_repack import DELTA, THIRD_ID, TABLE_START, TABLE_END, POOL_START, POOL_END, require, sha, read, u32, write_fresh


def writes_register(word, register):
    op=word>>26
    if op==0:
        function=word&63
        return function not in (8,12,13,24,25,26,27) and (word>>11&31)==register
    if op==3:return register==31
    if op==1 and (word>>16&31) in (16,17):return register==31
    if op in (8,9,10,11,12,13,14,15,32,33,34,35,36,37,38):return (word>>16&31)==register
    if op in (16,17,18,19) and (word>>21&31) in (0,2):return (word>>16&31)==register
    return False


def pair_scan(data, targets, window):
    words=struct.unpack('<'+'I'*(len(data)//4),data)
    result=[]
    for i,word in enumerate(words):
        if word>>26!=15 or POOL_START<=DELTA+i*4<POOL_END:continue
        reg=word>>16&31
        if not reg:continue
        upper=(word&65535)<<16
        for j in range(i+1,min(i+window+1,len(words))):
            value=words[j];op=value>>26
            if (value>>21&31)==reg and op in (8,9,13,32,33,34,35,36,37,38,40,41,42,43,46):
                low=value&65535
                target=(upper|low) if op==13 else (upper+(low if low<32768 else low-65536))&0xffffffff
                if target in targets:
                    result.append({'lui':hex(DELTA+i*4),'use':hex(DELTA+j*4),
                                   'target':hex(target),'opcode':op})
            if writes_register(value,reg):break
    return result


def inspect(data):
    require((len(data),sha(data))==THIRD_ID,'Original identity')
    entries=[at+u32(data,at) for at in range(TABLE_START,TABLE_END,4)]
    targets=set(entries+[0x80037038,0x8003703c,0x80037fa0,0x80037fa4,
                         0x800506f0,0x800506f4,0x80036ea4,0x80036ea8])
    short=pair_scan(data,targets,12);long=pair_scan(data,targets,64)
    require(short==long and len(short)==5,'Bounded LUI reference census changed')
    literal=[]
    for target in sorted(targets):
        needle=struct.pack('<I',target);p=data.find(needle)
        while p>=0:
            address=DELTA+p
            if not POOL_START<=address<POOL_END:
                literal.append({'target':hex(target),'location':hex(address)})
            p=data.find(needle,p+1)
    gates={0x80070724:0x3c048003,0x80070728:0x8c846ea4,0x8007072c:0x0c01a5ef,
           0x80070734:0x24440004,0x80070738:0x0c01514e,0x8007073c:0x02402821,
           0x800697f0:0x03e00008,0x800697f4:0x00821021,
           0x80086fc8:0xae030024,0x800a5e54:0xae030024}
    for address,value in gates.items():require(u32(data,address)==value,'Known path gate')
    spans=[(0x800697bc,0x800697f8),(0x80070724,0x80070764),(0x80054538,0x80054830),
           (0x8006f758,0x8006f9ec),(0x80086f78,0x80086fcc),(0x800a5e04,0x800a5e58)]
    return {'scope':'Known original-image address patterns, no CFG/overlay completeness or metadata deletion',
        'input_sha256':sha(data),'lui_pair_windows':[12,64],'same_register_clobber_stops_scan':True,
        'bounded_lui_pairs':short,'literal_pointer_patterns_outside_pool':literal,
        'font_read_contract':{'raw_bytes':90112,'glyph_stride':32,'storage_slots':2816,
           'glyph_count_is_boundary_fact_not_runtime_range_proof':True,'runtime_index_bound_check_found':False,
           'narrow_glyph_source_read_offsets':'0,2,...,30','wide_glyph_source_read_offsets':'0..31'},
        'map_prefix_contract':{'table_anchor_loads_found':1,'resolver_reads_target_prefix':False,
           'consumer_unconditionally_adds_four':True,'known_decoder_reads_input_minus_four':False,
           'decoded_map_header_is_separate':True,'physical_prefix_removal_implemented':False,
           'theoretical_stream_count_with_original_and_f_resource0':70,
           'theoretical_prefix_bytes_saved_keeping_first_prefix':276,
           'theoretical_capacity_remaining_after_111_byte_shortfall':165,
           'current_probe_sc01_validation_would_reject':True},
        'source_spans':[{'start':hex(a),'end_exclusive':hex(b),'sha256':sha(read(data,a,b-a))} for a,b in spans],
        'limits':['Pattern scan is not control-flow-aware dataflow or a proof of consumer completeness.',
          'References inside the original asset pool are excluded from pattern reporting.',
          'No external overlay or unusual computed-address exclusion is claimed.',
          'Prefix omission is theoretical only and violates the current physical-record validation contract.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('third_exe',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();data=args.third_exe.read_bytes();result=inspect(data)
    require(args.third_exe.read_bytes()==data,'Original changed')
    write_fresh(args.output,(json.dumps(result,indent=2)+'\n').encode())
    print('PASS: five known LUI/load pairs; no known runtime sc01 reader; no prefix removed')


if __name__=='__main__':main()
