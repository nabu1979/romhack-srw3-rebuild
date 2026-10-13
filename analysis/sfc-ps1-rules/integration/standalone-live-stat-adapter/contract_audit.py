# SPDX-License-Identifier: MIT
"""Narrow reassembly/startup contracts; retain no original instruction bytes."""
import struct
import generate_candidate as gen
import bootstrap as boot


def relocation_comparison(g):
    prior=gen.load_module(gen.INTEGRATION/'split-live-stat-adapter/generate_candidate.py','standalone_split_compare')
    old=prior.generate();delta=gen.EXTERNAL_START-prior.EXTERNAL_START
    gen.require(delta==-2448,'Unexpected standalone shift')
    changed=[]
    for index,(before,after) in enumerate(zip(old['spans'],g['spans'])):
        gen.require(before['reserved_bytes']==after['reserved_bytes'],'Span reservation changed')
        diffs=[]
        for offset in range(0,before['reserved_bytes'],4):
            x=struct.unpack_from('<I',before['payload'],offset)[0];y=struct.unpack_from('<I',after['payload'],offset)[0]
            if x!=y:
                diffs.append(offset)
                if index==0:
                    gen.require(offset==788 and x>>26==y>>26==2,'Unexpected function edit')
                    gen.require(gen.jump_word(g['labels']['bridge'],gen.EXTERNAL_START)==y,'New bridge target')
                else:
                    gen.require(x>>26==y>>26==13 and (x&0xffff0000)==(y&0xffff0000),'Expected only table address ORI lower')
                    gen.require((y&65535)-(x&65535)==delta,'Table pointer shift mismatch')
        expected=[788] if index==0 else [392,592,704,736]
        gen.require(diffs==expected,'Unexpected relocated word changes')
        changed.append(dict(span=after['name'],word_offsets=diffs,changed_words=len(diffs)))
    gen.require(old['table_bytes']==g['table_bytes'],'Stat table changed')
    gen.require(old['source_bundle']==g['source_bundle'],'Source scope changed')
    gen.require(old['mapping']==g['mapping'],'Original function mapping changed')
    return dict(previous_layout_digest=old['layout_digest'],new_layout_digest=g['layout_digest'],external_shift_bytes=delta,
                changed_words=changed,unchanged_source_table=True,unchanged_original_function_mapping=True,
                only_bridge_and_four_table_pointer_operands_changed=True)


def startup_contract():
    d,load=gen.original()
    def read(lo,hi):return d[lo-load+2048:hi-load+2048]
    def word(at):return struct.unpack('<I',read(at,at+4))[0]
    def signed16(x):return (x&65535)-65536 if x&32768 else x&65535
    def pair(high,low):
        a,b=word(high),word(low)
        gen.require(a>>26==15 and b>>26==9,'Known LUI/ADDIU shape')
        gen.require((a>>16&31)==(b>>21&31)==(b>>16&31),'Known address register chain')
        return (((a&65535)<<16)+signed16(b))&0xffffffff
    spans=[('clear',0x80054274,0x80054298,'4a643ffca17367c30424b3ef2ae711b9588f43dc8b494ab4aeba9fbf6cd1e954'),
           ('stack_heap',0x80054298,0x8005431c,'ef8b51f512d5e19eb54e0acac095afea38716651783ece12ae4dbe09286bc592'),
           ('post_heap_retained',0x80054308,0x8005431c,'d75407a3d0de82f2c230d4336216149da046fa81b3663d1e77ba3e5b60327394'),
           ('flushcache_stub',0x8010b140,0x8010b150,'bf6f4999a7f56522dbf2626c937da16585d7aa48c33a939b8d8bbfa4c04ed213')]
    witnesses=[]
    for name,start,end,digest in spans:
        gen.require(gen.sha(read(start,end))==digest,'Original known witness '+name)
        witnesses.append(dict(name=name,start=hex(start),end_exclusive=hex(end),sha256=digest))
    gen.require(struct.unpack_from('<I',d,0x10)[0]==boot.ORIGINAL_ENTRY,'Original entry')
    gen.require((pair(0x80054274,0x80054278),pair(0x8005427c,0x80054280))==boot.CLEAR,'Known clear')
    gen.require(pair(0x800542c4,0x800542c8)+4==boot.OWNER,'Original heap base')
    delay=word(0x80054304)
    gen.require(delay>>26==8 and (delay>>21&31)==(delay>>16&31)==4 and signed16(delay)==4,'Preserve original ADDI +4 delay')
    # Calculate the single approved lower operand. Do not modify an EXE buffer.
    before_delay=boot.OWNER_END-4;lower=before_delay&65535
    modeled=((word(0x800542c4)&65535)<<16)+signed16(lower)
    gen.require(modeled&0xffffffff==before_delay,'Signed heap operand')
    size=word(0x80054324)-word(0x80124408)-(before_delay&0x1fffffff)
    gen.require(size==0x9a350 and modeled+4+size==boot.HEAP_END,'Original heap arithmetic')
    # The known 16-byte stub dispatches BIOS A0(44h); no BIOS body is executed.
    stub=[word(boot.FLUSH+i*4) for i in range(4)]
    gen.require(stub[0]>>26==9 and stub[0]>>21&31==0 and stub[0]>>16&31==10 and (stub[0]&65535)==0xa0,'FlushCache A0 dispatch')
    gen.require(stub[1]>>26==0 and stub[1]>>21&31==10 and stub[1]&63==8,'FlushCache dispatch JR')
    gen.require(stub[2]>>26==9 and stub[2]>>21&31==0 and stub[2]>>16&31==9 and (stub[2]&65535)==0x44,'FlushCache selector delay')
    gen.require(stub[3]==0,'FlushCache bounded stub tail')
    return dict(original_source_sha256=gen.sha(d),known_span_witnesses=witnesses,
        planned_heap_operand_site='0x800542c8',planned_operand_before_original_delay=hex(before_delay),
        original_addi_plus4_retained=True,heap_base=hex(boot.OWNER_END),heap_size=hex(size),heap_end=hex(boot.HEAP_END),
        original_post_heap_80054308_onward_preserved_by_no_edit=True,
        cache_title_metadata_hooks_added=False,original_exe_changed=False,
        flushcache_stub_identity_and_a0_44_dispatch_checked=True,
        original_startup_or_bios_body_executed=False)
