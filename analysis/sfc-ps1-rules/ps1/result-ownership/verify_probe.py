# SPDX-License-Identifier: MIT
"""Verify bounded Redux observations, private original-byte copies, and local write sets."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from safe_outputs import reject_output_aliases
from build_probe import BASE, CASES, EXPECTED, SLICES


def sha(b): return hashlib.sha256(b).hexdigest()
def read_word(b, address): return struct.unpack_from('<I', b, address-BASE+2048)[0]
def signed16(n): return (n & 65535)-65536 if n & 32768 else n & 65535

def direct_ea(b, first_pc, last_pc, addiu=False):
    first, last = read_word(b, first_pc), read_word(b, last_pc)
    assert last_pc == first_pc+4
    assert first >> 26 == 15 and (first >> 21) & 31 == 0
    base = (first >> 16) & 31
    assert base != 0 and (last >> 21) & 31 == base
    assert last >> 26 == (9 if addiu else 35 if last_pc == 0x80095a4c else 41)
    return (((first & 65535) << 16)+signed16(last)) & 0xffffffff


def verify(source, workdir, output):
    reject_output_aliases([source]+[workdir/name for name in ('probe.exe', 'probe-manifest.json', 'observed.json', 'run.json')],
                          [output/name for name in ('runtime-results.json', 'slice-evidence.json')])
    original=source.read_bytes(); assert sha(original)==EXPECTED
    fixture=(workdir/'probe.exe').read_bytes()
    manifest=json.loads((workdir/'probe-manifest.json').read_text())
    observed=json.loads((workdir/'observed.json').read_text())
    metrics=json.loads((workdir/'run.json').read_text())
    assert manifest['source_sha256']==EXPECTED and sha(fixture)==manifest['fixture_sha256']
    assert manifest['cases']==CASES and len(observed['cases'])==len(CASES)
    assert observed['pc']==int(manifest['done'],16)
    assert metrics['returncode']==0 and not metrics['timed_out']
    assert manifest['source_bytes_copied']==396
    spans=[]
    for label,start,end,own in SLICES:
        src=original[start-BASE+2048:end-BASE+2048]
        dst=fixture[start-BASE+2048:end-BASE+2048]
        assert src==dst
        if own:
            assert fixture[end-BASE+2048:end-BASE+2056]==struct.pack('<II',0x03e00008,0)
        spans.append(dict(name=label,start=hex(start),end_exclusive=hex(end),bytes=len(src),sha256=sha(src),
                          copied_byte_identical=True,original_addresses_preserved=True,own_return_outside_slice=hex(end) if own else None))
    raw_slot=direct_ea(original,0x80095a48,0x80095a4c)
    display_base=direct_ea(original,0x800d0c50,0x800d0c54,True)
    clear_field=direct_ea(original,0x800dbcdc,0x800dbce0)
    assert (raw_slot,display_base,clear_field)==(0x8013bd34,0x80156cb8,0x8013c114)
    # A1 is explicitly DISPLAY in the fixture. No JAL/callee exists in this slice.
    writes=[]
    for pc in range(0x800d0c50,0x800d0ce8,4):
        w=read_word(original,pc); op=w>>26
        assert op != 3
        if op in (40,41,42,43,46):
            writes.append(dict(pc=hex(pc),opcode=op,base_register=(w>>21)&31,offset=signed16(w)))
    assert [(x['pc'],x['opcode'],x['base_register'],x['offset']) for x in writes]==[
        ('0x800d0c84',41,4,0x770),('0x800d0cbc',41,5,0xe),('0x800d0cc4',41,5,0xe),
        ('0x800d0ce0',41,5,0xe),('0x800d0ce4',41,5,0xe)]
    rows=[]
    for c,row in zip(CASES,observed['cases']):
        assert row['name']==c['name']
        d=c['damage']; first_raw=c['raw_hp']-d*min(c['commits'],1); final_raw=c['raw_hp']-d*c['commits']
        first_step=max(d>>2,1) if d else 0
        secondary=0 if c['absorb'] else d
        end_display=min(c['display_hp']+d,100) if c['absorb'] else max(c['display_hp']-d,0)
        first_display=min(c['display_hp']+first_step,100) if c['absorb'] else max(c['display_hp']-first_step,0)
        expected=dict(produced_primary=d,produced_secondary=d,raw_after_first_commit=first_raw,
            raw_after_second_commit=final_raw,queued_first=d,secondary_after_enqueue=secondary,
            queued_after_repeat_enqueue=d,display_after_first_step=first_display,raw_after_first_step=final_raw,
            pending_after_first_step=d-first_step,display_after_drain=end_display,raw_after_drain=final_raw,
            pending_after_drain=0,primary_end=d,secondary_end=secondary,display_after_extra_steps=end_display,
            raw_after_extra_steps=final_raw,pending_after_extra_steps=0,
            raw_guard_0=0xa55aa55a,raw_guard_10=0xa55aa55a,raw_guard_18=0xa55aa55a,
            display_guard_0=0xa55aa55a,result_guard_6=0xa55a,
            accumulator_guard_before=0xa55aa55a,accumulator_guard_after=0xa55aa55a)
        assert row['observed']==expected,(c['name'],row['observed'],expected)
        rows.append(dict(name=c['name'],input=c,observed=row['observed'],expected=expected,pass_=True))
    output.mkdir(parents=True,exist_ok=True)
    result=dict(schema_version=1,scope='Post-decision D=30/D=0 result-consumption inputs; not hit/miss calculation or complete battle',
        source_sha256=EXPECTED,all_passed=True,case_count=len(rows),numeric_field_checks=sum(len(x['expected']) for x in rows),
        original_input_unchanged=source.read_bytes()==original,retail_bios_used=False,game_save_or_disc_loaded=False,
        original_boot_entry_executed=False,source_bytes_copied=396,cases=rows,
        execution=metrics,limitations=['Ordinary result+4-to-presentation-queue enqueue is self-authored input, not original path execution',
        'Raw HP commit is a bounded non-kill/non-absorb slice, not full 0x800957a8',
        'Hit scheduler, damage calculation, game initialization, GPU output, and real hardware are not exercised',
        'SFC-final HP=70 is a fixture initial condition; no SFC logic is executed'])
    (output/'runtime-results.json').write_text(json.dumps(result,indent=2)+'\n')
    evidence=dict(schema_version=1,source_sha256=EXPECTED,slices=spans,control_transfers=manifest['slices'],
        effective_address_checks={'raw_unit_pointer_slot':hex(raw_slot),'display_accumulator_base':hex(display_base),'secondary_damage_clear':hex(clear_field)},
        display_slice_writes=writes,display_pointer_input='A1=0x8015d948, a separate display descriptor; raw unit table value=0x801d0000',
        boundary='Own JR RA/NOP at four slice ends; no original instruction bytes inside a copied span are modified',
        original_reader_branch='Action 0 makes the branch at 0x800959a4 not taken; its delay slot supplies negative damage',
        ordinary_enqueue_not_proved=True)
    (output/'slice-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    return dict(all_passed=True,cases=len(rows),numeric_field_checks=result['numeric_field_checks'],source_bytes_copied=396)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source_exe',type=Path)
    p.add_argument('workdir',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    print(json.dumps(verify(a.source_exe,a.workdir,a.output)))
