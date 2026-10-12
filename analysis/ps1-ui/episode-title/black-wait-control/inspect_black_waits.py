# SPDX-License-Identifier: MIT
"""Read-only gates for the first-episode long-black classification.

No emulator, game code execution, media changes, raw asset output, or repository
writes. Output contains addresses, scalar fields, hashes, and classifications.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

BASE = 0x80010000
EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
MAP_SHA = 'e5f4c77348691aed14ea62a8014f70f69f7eac096bc37e76ac90e5cb343b94b0'
SPANS = {
    'main_script_before_map': (0x80010bd0, 0x80010c26),
    'map_dispatch_initializer_loader': (0x8008550c, 0x80086d70),
    'command_dispatch_and_resource_load': (0x8008b718, 0x8008bbc4),
    'archive_reader': (0x80058724, 0x80059164),
    'whole_file_read_wrapper': (0x80059234, 0x80059274),
    'read_callbacks_and_completion': (0x80100510, 0x80100eb0),
    'vsync_reader': (0x800fce70, 0x800fd05c),
    'async_completion_gate': (0x800ddb90, 0x800ddbc4),
}
# Narrow numerical instruction gates. These are not a full MIPS interpreter.
GATES = {
    0x800858ec: 0x24040011, 0x800858f0: 0x2405ffff,
    0x800858f4: 0x240600bd, 0x800858fc: 0x0c0163fa,
    0x8008b9e4: 0x24040002, 0x8008b9e8: 0x00002821,
    0x8008b9f0: 0x00a03821, 0x8008ba04: 0x0c01648d,
    0x8008ba10: 0x0c01514e,
    0x80086250: 0x24040001, 0x80086298: 0x90460010,
    0x800862ac: 0x24c6ffff, 0x800862b4: 0x0c0163fa,
    0x800862c4: 0x0c01514e, 0x800863fc: 0x0c01514e,
    0x800865f4: 0x00002021, 0x80086600: 0x90460390,
    0x8008660c: 0x0c0163fa, 0x80086610: 0x30c6003f,
    0x80086630: 0x0c01514e,
    0x80058b34: 0x0c040304, 0x80058b3c: 0x00002021,
    0x80058b40: 0x0c04036b,
    0x80100d20: 0xae140000, 0x80100a4c: 0xae020014,
    0x8010068c: 0x2442ffff, 0x80100690: 0xac820014,
    0x80100784: 0xae020024, 0x80100530: 0xae000024,
    0x80100de0: 0x2404ffff, 0x80100dec: 0x246304b0,
    0x80100e1c: 0x2463003c, 0x80100e4c: 0x8e420000,
    0x80100e5c: 0x1200ffdf, 0x80100e64: 0x1e00ffdd,
    0x800ddb98: 0x8c420004, 0x800ddba0: 0x14400006,
    0x800ddba8: 0x8c630d50, 0x800ddbac: 0x24020002,
    0x800ddbb0: 0x14620002, 0x800ddbb8: 0x24026001,
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def need(condition, message):
    if not condition:
        raise ValueError(message)

def u32(b, offset):
    need(0 <= offset <= len(b)-4, 'Read outside input')
    return struct.unpack_from('<I', b, offset)[0]

def inspect(root):
    root = Path(root)
    av = root / 'episode-title/japanese-title-audio/private/av-01'
    files = {
        'original_exe': root/'private/inputs/ps1-extracted/boot.exe',
        'original_scenario': root/'private/inputs/ps1-extracted/3_SCE.BIN',
        'original_map': root/'private/inputs/ps1-extracted/3_MAP.BIN',
        'observed_exe': av/'loaded-exe.payload',
        'observed_ram': av/'title-return.ram',
        'events': av/'events.jsonl',
        'state_runs': root/'episode-title/fade-timing/public/long-black-state-runs.json',
        'observer': root/'episode-title/japanese-title-audio/public/observe_native.lua',
    }
    data = {k:p.read_bytes() for k,p in files.items()}
    exe, sce, mp = (data[k] for k in ('original_exe','original_scenario','original_map'))
    need((len(exe), sha(exe)) == (1230848, EXE_SHA), 'Unestablished original EXE')
    need(sha(sce) == SCE_SHA and sha(mp) == MAP_SHA, 'Unestablished original resources')
    need(exe[:8] == b'PS-X EXE' and u32(exe,0x18) == BASE, 'EXE layout')
    word = lambda a: u32(exe,a-BASE+0x800)
    for a, expected in GATES.items():
        need(word(a) == expected, 'Instruction gate mismatch at '+hex(a))
    dispatch = {
        '80': (0x8011dc08+0x80*4, 0x8008550c),
        '80/00': (0x801224ec, 0x80085550),
        '80/01': (0x801224f0, 0x80086244),
        '90': (0x8011dc08+0x90*4, 0x8008b718),
        '90/01': (0x801226c0, 0x8008b9e0),
        '7A/01': (0x801235d8, 0x800ddb90),
    }
    for name,(a,v) in dispatch.items():
        need(word(a) == v, 'Dispatch mismatch: '+name)
    need(exe[0x80010be9-BASE+0x800:0x80010bec-BASE+0x800] == bytes([0x80,0,1]), 'First 80 mode')
    need(exe[0x80010bee-BASE+0x800:0x80010bf0-BASE+0x800] == bytes([0x90,1]), '90 mode')
    spans = []
    for name,(a,z) in SPANS.items():
        original = exe[a-BASE+0x800:z-BASE+0x800]
        observed = data['observed_exe'][a-BASE:z-BASE]
        need(original == observed, 'Observed consumer differs: '+name)
        spans.append({'name':name,'start':hex(a),'end_exclusive':hex(z),
                      'sha256':sha(original),'observed_equals_original':True})
    filenames = {}
    for idx, expected in [(0,b'\\3_BANK.BIN'),(1,b'\\3_MAP.BIN'),(2,b'\\P_KOM.PAC'),(17,b'\\EFFECT.BIN')]:
        p = word(0x8011d138+idx*4)-BASE+0x800
        name = exe[p:exe.index(0,p)]
        need(name == expected, 'Filename mismatch')
        filenames[str(idx)] = name.decode()
    sce_start = 8+u32(sce,8)
    script_file_offset = sce_start + 0x801923f7 - 0x8019141c
    need(sce[script_file_offset:script_file_offset+2] == bytes([0x80,1]), 'Scenario loader instruction')
    need(data['observed_ram'][0x1923f7:0x1923f9] == bytes([0x80,1]), 'Observed loader instruction')
    map_start = u32(mp,0)
    bank_index = mp[map_start] & 63
    need(bank_index == 9 and data['observed_ram'][0x150390]&63 == 9, 'Bank index')
    observer = data['observer'].decode()
    need('cd_pending=u32(0x80150d54),cd_state=u32(0x80150d50)' in observer, 'Observed fields')
    events = [json.loads(line) for line in data['events'].splitlines()]
    ev = [e for e in events if 9580 <= e.get('frame',-1) <= 9942]
    direct_sync = [e for e in ev if e.get('cpu_pc') == 0x80100de4]
    need(any(e['frame']==9640 and e['state']['vm_argument']==0x80010bef for e in direct_sync), 'Observed sync PC witness')
    need(any(e['kind']=='map_loader' and e['frame']==9831 for e in ev), 'Observed loader entry')
    runs = json.loads(data['state_runs'])
    required = [(9584,9622,'0x80','0x80010BEA'),(9622,9662,'0x90','0x80010BEF'),(9832,9942,'0x80','0x801923F8')]
    selected = []
    for a,z,op,arg in required:
        matching = [r for r in runs if r['first_frame']==a and r['next_frame']==z and r['vm_opcode']==op and r['vm_argument']==arg]
        need(len(matching)==1, 'Measured interval witness')
        need(matching[0]['cd_pending']==0 and matching[0]['cd_state']==2, 'Interval CD fields')
        selected.append(matching[0])
    for k,p in files.items():
        need(sha(p.read_bytes()) == sha(data[k]), 'Input changed during read: '+k)
    return {
        'schema':'srw3-long-black-consumers-v1',
        'input_sha256':{k:sha(v) for k,v in data.items()},
        'consumer_spans':spans,
        'instruction_gate_count':len(GATES),
        'dispatch':{k:{'table_address':hex(a),'consumer':hex(v)} for k,(a,v) in dispatch.items()},
        'file_names':filenames,
        'script_arguments':{'first_80':hex(0x80010bea),'first_90':hex(0x80010bef),'map_80':hex(0x801923f8),'scenario_file_offset':hex(script_file_offset)},
        'resource_requests':[
            {'consumer':hex(0x80085550),'file_id':17,'index':189},
            {'consumer':hex(0x8008b9e0),'file_id':2,'whole_file':True},
            {'consumer':hex(0x80086244),'file_id':1,'index':0},
            {'consumer':hex(0x80086244),'file_id':0,'index':bank_index}],
        'measured_intervals':selected,
        'sdk_completion':{'sync_entry':hex(0x80100dac),'blocking_argument':0,
            'remaining_sectors':hex(0x80125984),'completion_handshake_flag':hex(0x80125994),
            'sector_decrement':hex(0x8010068c),'handshake_clear':hex(0x80100530),
            'loop_backedges':[hex(0x80100e5c),hex(0x80100e64)],
            'progress_timeout_vsync':60,'overall_timeout_vsync':1200,
            'observed_direct_sync_frame':9640,'observed_direct_sync_pc':hex(0x80100de4)},
        'async_completion':{'consumer':hex(0x800ddb90),'pending_address':hex(0x80150d54),'required_pending':0,'state_address':hex(0x80150d50),'required_state':2},
        'classification':'Synchronous resource reads and initialization, plus separate asynchronous completion gates; no demonstrated removable fixed display delay or duplicate load.',
        'limits':['Static control flow plus existing sparse observations, not a dynamic call profile.',
                  'Duration is PCM-derived display occupancy, not exact time in a specific callee.',
                  'No new game run, RAM write, original edit, repository edit, or external upload.']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root'); p.add_argument('--output',required=True)
    args=p.parse_args()
    root=Path(args.root).resolve(); out=Path(args.output).resolve()
    allowed=root/'episode-title/black-wait-control'
    need(out.is_relative_to(allowed), 'Output must be in the owned black-wait-control directory')
    need(not out.exists(), 'Refusing to replace existing output')
    result=inspect(root)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('PASS: read-only consumer, input-integrity and recorded-state gates')

if __name__ == '__main__':
    main()
