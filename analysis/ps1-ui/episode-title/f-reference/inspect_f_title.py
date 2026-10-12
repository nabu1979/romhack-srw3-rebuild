# SPDX-License-Identifier: MIT
"""Bounded read-only SLPS-01727 title/map evidence. No game payload is exported.

Inputs are original EXE/SCEDATA, private natural captures, and exact observer
sources. Replays validate the same path; they are not additional scenario coverage.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct

EXE_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
SCE_SHA = 'eedef2c4db11c52c638f22f4e8292117175ec701b8feffb7a2f28acc24ae23aa'
DISC_SHA = '4cba0996b97c40d0602019dfb1730697b0461388946d2270603c4efd2e385b25'
BIOS_SHA = '23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'
APP_SHA = 'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec'
CARD_SHA = 'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5'
VERSIONS = {
    'observe_phase_v1.lua': 'b1d73a2daa9b4bbe066b707410a405a777f5686c55a3a26c2607b25dd4aeec95',
    'observe_phase_v2.lua': '2e677732f00b8b3b1416f76954bc16df005f3568ae04cc572dba942780dd3c4f',
    'observe_phase_v3.lua': 'ff96ad277498467b7f879f4720fc8d565e87ea9f50f5dd7ec65c4e3a40f40de6',
    'observe_phase_v4.lua': '9a20ec620e7dead7a2b60c42fbee39575f690d20411bb3b7521a7cc95f30d70c',
    'observe_phase.lua': 'f6b4280fe1268f84013cddc1a5f65e64ff7325eb557df4899b96221de07c11e2',
}
SOURCES_BY_RUN = {**{i:'observe_phase_v1.lua' for i in range(1,8)},
    8:'observe_phase_v2.lua',9:'observe_phase_v3.lua',10:'observe_phase_v4.lua',11:'observe_phase.lua'}
PARENTS = {**{i:i-1 for i in range(2,10)},10:7,11:8}
# Inserted below: hashes of unmodified captured evidence, not captured contents.
PINNED_FILES = {
  "run01": {
    "events.jsonl": "2ae9fc60fa03fa4f28ffb7c9e17fc64585451af6923c3858e155bd8c28440541",
    "final.snapshot": "b7a5c1e544581573e986499859fd98fd85b9acb88cb22272b426ae0114d7934e",
    "final.pixels": "76729054429e44b77122ea89246165164e80e50af549203248688f593449bca8",
    "run.json": "223b4b68b74f6649e53b0da2c4202c64171af2a077f3b516f57d6c6bdb5ea4df"
  },
  "run02": {
    "events.jsonl": "3b7bf87ac863994a701120f1537a4d29b3f6ef1b2bf02c76a1feb387de554f8c",
    "final.snapshot": "2aadfb8af52698cd7aa8d767fd98825a7e381fe7d451dfe6c517a9d4f9ef0872",
    "final.pixels": "493fc3a263f160740d1d596f42b3b4e68333838743742b40de6b4eb6cb5cdd57",
    "run.json": "7c3248bcda65b1dfc14fd64d6333a6634a994942829cdc5d2ad4fbf194e83258"
  },
  "run03": {
    "events.jsonl": "6adc7f99082b1e76729f4f2111181b2d7823b09f069f075f70169c9e80d89bd3",
    "final.snapshot": "7968c26bf0bef159073be54cc22427fdd4c04afd97a4b5836b14020842594851",
    "final.pixels": "3510438c9194644f6894dfa4f0b5c4471365c39d7e4fbf8ca9da9b7e012f99ef",
    "run.json": "c8105114afbc537d44d6300cec740e62c042a4a31d732a2bd995b45ac9295a71"
  },
  "run04": {
    "events.jsonl": "31cd894606d6815120ed2d441f4899081fd7cae4579f506111edd0b1daab52ea",
    "final.snapshot": "3a9252ad792c59bb212197fe1f2a3194b85784bb2d7e3b274ef594fbb0ea660d",
    "final.pixels": "76729054429e44b77122ea89246165164e80e50af549203248688f593449bca8",
    "run.json": "c3c688ec61d17857a4ed3e5c6f04d5dee3c9083828f6796a7f9336bc26ba84e7"
  },
  "run05": {
    "events.jsonl": "e0cd6e0d8ade361300e5e7169ad210730c44479b28b4ca5439045f3486b9e360",
    "final.snapshot": "8a3cd14320f7061ae0a9cfa7c415a1e78ed10ae804fae59923414c1bbf1e1840",
    "final.pixels": "ea094197d3e6f167538d6aa60692ed18a8b8efa22ddbf3f29d956c998dce22ac",
    "run.json": "5cf03eecf3ef5312eae3f541589826c11d76ccac5f4e67f5c6e48dae087447c5"
  },
  "run06": {
    "events.jsonl": "1475556dcf63023906455f7e71fdec810824bde66e5395ca2f0c703cad3f7de6",
    "final.snapshot": "3e3456f38a7b1774d56396d2ecd6c05caab37afa32d3f8d3c018d49942338b20",
    "final.pixels": "b08892c9b9634ad436e74ea362d7ddf799884ddbd32c68141654c704a383df0f",
    "run.json": "eb6134b64b7ac5f685c304f1ebd144363e4bc6773fb7e89a9cd0e6a5ac3160d9"
  },
  "run07": {
    "events.jsonl": "fe6775c3337ecd4ea7512cd39f75d49b2a27eda9bfa2ba545473431de3d9b230",
    "final.snapshot": "961fe66fd9f2b72e8f354f1cac88aacdbf8d173ea64eced8c29239a2df694b47",
    "final.pixels": "76729054429e44b77122ea89246165164e80e50af549203248688f593449bca8",
    "run.json": "d6415eabc67e66f6e8e9e0eee9d622bb3ab7ca42b81f537468fb8fbcad7f6d0a"
  },
  "run08": {
    "events.jsonl": "26b1ceff1a283cae321279b52f4534b26dcbe18b45b0da0e964f73140e810df6",
    "final.snapshot": "71f6de7527f41689fe5f077ec2791a83ab7829ac1ce9e34cd44bd32ad2adf3fb",
    "final.pixels": "981056f1750d18ecb70571e96fad8aa811137533251ad79d65c7b722e4e4da89",
    "run.json": "b2a3ca701887ed466b26d45a61c6ff3561945f2aa32f8619b08b289f9ac38941"
  },
  "run09": {
    "events.jsonl": "2d19528dc9e8a6bc17a275f793e432ae9749fad23b3c8beac909d905db36f64d",
    "final.snapshot": "e08e2e5810304ec5491d5159614f526db43774b048cc171e82e6646c18b925d9",
    "final.pixels": "90640f2f6957c9f9f138254a79bb88f009cdf3671d396e12f83c27c25cec6411",
    "run.json": "7911978a55062bf9844dd2aec44937da963fcda1caf70dc67a141fbda05dd81f"
  },
  "run10": {
    "events.jsonl": "e5cb2c1847c17fd88f35ddd374c304f06d80df29c8646ea1b6327bc42a2c4894",
    "final.snapshot": "22c2d9d94ef34a5c92ddc3e4d146db43f5dad45a731bc93866186bd3b07b724d",
    "final.pixels": "d258f3f47cafd054253ac716996bac7e9ce2349b7f661866478492e70be24deb",
    "run.json": "4bc299ca91a17bc8f3cdff383198aa55508eef74716d2e7b9ef16f87bf9246fb"
  },
  "run11": {
    "events.jsonl": "587262ffdd7d34294ef2f622f506fa7ecb35587e562b8d6e1e898b403098d960",
    "final.snapshot": "74fd0b08e47ea00e5b12fc223517cdb07d87dca8583c08f04cc65bd4b84c2e1d",
    "final.pixels": "8cd4bc1885052b55efd6ff0f57b526505318bfd0410dcef05a07cac6fd858370",
    "run.json": "ea0cb126fd9000b1149d8c2ddb1c34ffd03486375ec6c46b78a7f0f7964085f1"
  }
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def word(data, offset):
    require(0 <= offset <= len(data)-4, 'Word outside input')
    return struct.unpack_from('<I', data, offset)[0]


def varint(data, offset):
    result = 0
    for shift in range(0,70,7):
        require(offset < len(data), 'Truncated varint')
        b = data[offset]
        offset += 1
        result |= (b & 127) << shift
        if b < 128:
            return result, offset
    raise ValueError('Oversized varint')


def fields(data):
    offset = 0
    while offset < len(data):
        tag, offset = varint(data, offset)
        number, kind = tag >> 3, tag & 7
        require(number > 0, 'Invalid field number')
        if kind == 2:
            size, offset = varint(data, offset)
            require(offset+size <= len(data), 'Truncated protobuf field')
            yield number, kind, data[offset:offset+size]
            offset += size
        elif kind == 0:
            value, offset = varint(data, offset)
            yield number, kind, value
        elif kind in (1,5):
            size = 8 if kind == 1 else 4
            require(offset+size <= len(data), 'Truncated fixed protobuf field')
            offset += size
        else:
            raise ValueError('Unsupported protobuf wire kind')


def snapshot_ram(data):
    containers = [v for n,k,v in fields(data) if (n,k)==(3,2)]
    require(len(containers)==1, 'Missing/duplicate memory container')
    memories = [v for n,k,v in fields(containers[0]) if (n,k)==(1,2)]
    require(len(memories)==1 and len(memories[0])==8388608, 'Wrong memory backing')
    return memories[0]


def validate_source(run, source_bytes, expected):
    require(sha(source_bytes)==expected==run['observer_sha256'], 'Executed observer source mismatch')


def validate_events(events, final_frame, restored):
    require(events and events[-1]['kind']=='complete', 'Empty events or missing terminal marker')
    require(events[-1]['frame']==final_frame, 'Terminal frame mismatch')
    require(sum(e['kind']=='complete' for e in events)==1, 'Duplicate terminal marker')
    require([e['seq'] for e in events]==list(range(1,len(events)+1)), 'Event sequence mismatch')
    require(all(type(e['frame']) is int and 0<=e['frame']<=final_frame for e in events), 'Invalid event frame')
    require(all(a['frame']<=b['frame'] for a,b in zip(events,events[1:])), 'Event frame order changed')
    if restored:
        require(events[0]['kind']=='snapshot_restored' and events[0]['frame']==0, 'Restore marker missing')


def ordered_milestones(events, specifications):
    out = []
    prior = -1
    for label, frame, kind, pc, opcode in specifications:
        found = [(i,e) for i,e in enumerate(events) if e['frame']==frame and e['kind']==kind
                 and e['vm_argument_pc']==pc and e['vm_opcode']==opcode]
        require(len(found)==1, 'Missing or duplicated milestone: '+label)
        index, event = found[0]
        require(index>prior, 'Milestone order changed: '+label)
        prior = index
        out.append({k:event[k] for k in ('seq','frame','kind','vm_argument_pc','vm_opcode','selector','map')}
                   | {'label':label}
                   | {k:event[k] for k in ('map_flags','event_continuation') if k in event})
    return out


TITLE_MILESTONES = [
    ('roster_placement',44,'vm_dispatch',0x80191de8,0xca),
    ('first_event_yield',103,'scenario_yield',0x80191e18,0xe9),
    ('title_call',266,'vm_dispatch',0x80010a10,6),
    ('title_display_job',322,'vm_dispatch',0x801c177f,0x76),
    ('title_signal_wait',322,'vm_dispatch',0x801c178b,0x69),
    ('post_signal_delay',601,'vm_dispatch',0x801c178d,10),
    ('title_local_return',621,'vm_dispatch',0x801c1790,8),
    ('root_return',631,'vm_dispatch',0x80010a15,0x80),
    ('opening_event_continue',791,'vm_dispatch',0x80010a1c,6),
]
LOOP_MILESTONES = [
    ('opening_event_return',942,'vm_dispatch',0x80010a21,0xd0),
    ('map_command_loop_setup',953,'vm_dispatch',0x80010a56,0x84),
]


def inspect(exe_path, sce_path, captures, sources):
    exe, sce = exe_path.read_bytes(), sce_path.read_bytes()
    require((len(exe),sha(exe))==(1269760,EXE_SHA), 'Wrong EXE input')
    require((len(sce),sha(sce))==(705784,SCE_SHA), 'Wrong SCEDATA input')
    require(exe[:8]==b'PS-X EXE' and word(exe,0x18)==0x80010000, 'Wrong EXE mapping')
    ew = lambda address:word(exe,address-0x8000f800)
    gates = {0x80127bc0+0x80*4:0x800845f8,0x8012bba4:0x80085330,
        0x801451d8:0x8019ba54,0x801451dc:0x801910e8,0x80085384:0x90460010,
        0x80085398:0x24c6ffff,0x800c93dc:0xa0620010,
        0x800869a0:0x34420001,0x80073574:0x30620001,
        0x80073580:0x0c01ce1a,0x80127bc0+0x76*4:0x800e4130,
        0x8012cc30:0x800e4174,0x800e420c:0x0c017896,
        0x800e404c:0x0c016d3d,0x800e406c:0x0c016d23,
        0x800c8c84:0xac6276f8,0x8012bc60:0x80087e78}
    for address, expected in gates.items():
        require(ew(address)==expected, 'Static instruction/dispatch gate mismatch: '+hex(address))
    transfers = []
    for address, size, opcode, target in [(0x80010a0f,4,6,0x800108fc),
            (0x800108fe,2,3,0x80010906),(0x80010909,4,4,0x801c0000)]:
        offset = address-0x8000f800
        require(exe[offset]==opcode, 'Transfer opcode changed')
        actual = (address+1+int.from_bytes(exe[offset+1:offset+1+size],'little',signed=True)) & 0xffffffff
        require(actual==target, 'Transfer target changed')
        transfers.append({'opcode_address':hex(address),'target':hex(target),'opcode':opcode})
    start, end = 8+word(sce,8), 12+word(sce,12)
    require((start,end)==(0x2544,0x5e67), 'Scenario block changed')
    entry4 = start+16+word(sce,start+16)
    require(entry4==0x322e and sce[entry4:entry4+9]==bytes([196,15,41,44,196,0,27,128,1]), 'Map setup changed')
    placement = 0x3243
    require(sce[placement:placement+2]==bytes([202,1]), 'Placement boundary changed')
    p = placement+2
    count = 0
    while p+4<=end and sce[p]!=255 and sce[p+1]!=255:
        count += 1
        require(count<=32, 'Placement bound exceeded')
        p += 4
    require(count==9 and sce[p:p+2]==b'\xff\xff', 'Placement record count changed')
    rows, logs, raw_pixels, snapshots = {}, {}, {}, {}
    source_map = {}
    for number in range(1,12):
        name = f'run{number:02}'
        directory = captures/name
        pinned = PINNED_FILES[name]
        for filename, expected in pinned.items():
            require(sha((directory/filename).read_bytes())==expected, 'Captured file hash changed: '+name+'/'+filename)
        run = json.loads((directory/'run.json').read_text())
        final = json.loads((directory/'final.json').read_text())
        events = [json.loads(line) for line in (directory/'events.jsonl').read_text().splitlines()]
        validate_events(events,final['frame'],number!=1)
        version = SOURCES_BY_RUN[number]
        validate_source(run,(sources/version).read_bytes(),VERSIONS[version])
        require(run['returncode']==0 and not run['timed_out'] and run['inputs_unchanged'], 'Unsuccessful run')
        require(run['app_sha256']==APP_SHA and run['input_sha256']['bios']==BIOS_SHA and run['input_sha256']['bin']==DISC_SHA, 'Runtime input identity changed')
        require(final['frame']<=run['frames_bound'], 'Frame bound exceeded')
        applied = [{k:e[k] for k in ('frame','button','down')} for e in events if e['kind']=='controller']
        require(applied==[a for a in run['actions'] if a['frame']<=final['frame']], 'Controller provenance mismatch')
        for card in ('new-card1.mcd','new-card2.mcd'):
            require(sha((directory/card).read_bytes())==CARD_SHA, 'Generated card was changed')
        if number in PARENTS:
            parent = f'run{PARENTS[number]:02}'
            require(run['input_sha256']['snapshot']==PINNED_FILES[parent]['final.snapshot'], 'Snapshot lineage changed')
            require(sha((directory/'initial.pixels').read_bytes())==PINNED_FILES[parent]['final.pixels'], 'Restore pixels changed')
        logs[number] = events
        rows[name] = {'observer':version,'observer_sha256':VERSIONS[version],
            'event_sha256':pinned['events.jsonl'],'snapshot_sha256':pinned['final.snapshot'],
            'final_pixel_sha256':pinned['final.pixels'],'frames_bound':run['frames_bound'],
            'actual_frames':final['frame'],'wall_seconds':run['wall_seconds'],
            'parent':f'run{PARENTS[number]:02}' if number in PARENTS else None,
            'controller_actions':applied,'inputs_unchanged':True}
    title_events = ordered_milestones(logs[8], TITLE_MILESTONES)
    loop_events = ordered_milestones(logs[9], LOOP_MILESTONES)
    require(any(e['kind']=='first_map_command_loop' and e['frame']==953 for e in logs[11]), 'Final stop checkpoint missing')
    require(rows['run11']['actual_frames']==954, 'Loop checkpoint stop changed')
    def vm_rows(events):
        return [{k:v for k,v in e.items() if k!='seq'} for e in events if e['kind']=='vm_dispatch']
    short, long = vm_rows(logs[11]), vm_rows(logs[9])
    require(short==long[:len(short)], 'Loop replay differs from original VM prefix')
    require(sha((captures/'run10/final.pixels').read_bytes())==sha((captures/'run08/frame-0450.pixels').read_bytes()), 'Title replay differs')
    ram = snapshot_ram((captures/'run10/final.snapshot').read_bytes())
    rw = lambda address:word(ram,address & 0x1fffff)
    require(ram[0x530e4:0x53124]==exe[0x530e4-0x10000+0x800:0x53124-0x10000+0x800], 'RAM executable identity mismatch')
    require((rw(0x80145410),rw(0x80145414),rw(0x80145418))==(0x801c178b,0x69,3), 'Wrong title checkpoint')
    stack = [rw(0x801479c8+i*4) for i in range(3)]
    require(stack==[0x80010a14,0x801c02aa,0x801c0714], 'Title return stack changed')
    commands = [(0x801c1774,0x7b,2),(0x801c1776,0x7c,0),
        (0x801c177e,0x76,0),(0x801c178a,0x69,0),(0x801c178c,10,20),(0x801c178f,8,None)]
    for address, opcode, argument in commands:
        offset = address & 0x1fffff
        require(ram[offset]==opcode and (argument is None or ram[offset+1]==argument), 'Title command changed')
    require(rw(0x8014a610)==0x81b, 'Map flags not retained under title')
    require(all(e['map_flags']==0x81b for e in logs[8] if 266<=e['frame']<=621), 'Map flags changed within title interval')
    title_dispatch = [e for e in logs[8] if e['kind']=='vm_dispatch' and 266<=e['frame']<=621]
    require(not any(e['vm_opcode']==0x81 and e['a0_byte']==31 for e in title_dispatch), 'Unexpected third-game voice opcode')
    # This is a checked local absence, not proof of silence or absence of any audio.
    def crop(data, x, y, width, height):
        require(len(data)==320*232*2, 'Unexpected RGB555 capture size')
        return b''.join(data[((y+j)*320+x)*2:((y+j)*320+x+width)*2] for j in range(height))
    before = (captures/'run08/frame-0150.pixels').read_bytes()
    during = (captures/'run08/frame-0450.pixels').read_bytes()
    preserved = []
    for rect in [(0,0,50,232),(0,160,280,72)]:
        a,b = crop(before,*rect),crop(during,*rect)
        require(a==b, 'Selected map-background pixels changed')
        preserved.append({'rectangle':rect,'pixels':len(a)//2,'rgb555_sha256':sha(a)})
    visuals = []
    for n,name,description in [(7,'frame-1050','Briefing before map loading'),
        (8,'frame-0150','Map with placed units, before title'),(8,'frame-0450','Title over the same map and units'),
        (8,'frame-0600','Same map, title no longer visible'),(8,'final','Opening dialogue on map'),
        (9,'final','Movement range visible after ordinary controller input'),
        (11,'final','Map command-loop checkpoint, before unit action')]:
        visuals.append({'run':f'run{n:02}','capture':name,'description':description,
            'sha256':sha((captures/f'run{n:02}'/(name+'.pixels')).read_bytes())})
    natural_frames = sum(rows[f'run{i:02}']['actual_frames'] for i in range(1,10))
    replay_frames = sum(rows[f'run{i:02}']['actual_frames'] for i in (10,11))
    require(natural_frames+replay_frames<=18000, 'Total observation frame budget exceeded')
    wall = sum(r['wall_seconds'] for r in rows.values())
    require(wall<600, 'Aggregate runtime budget exceeded')
    require(sha(exe_path.read_bytes())==EXE_SHA and sha(sce_path.read_bytes())==SCE_SHA, 'Original input changed')
    return {'schema':1,'scope':'One natural first-episode route, SLPS-01727; read-only observation',
        'input_hashes':{'exe':EXE_SHA,'scedata':SCE_SHA,'disc':DISC_SHA,'bios':BIOS_SHA,'runtime':APP_SHA},
        'scenario':{'selector':1,'block_start':hex(start),'block_end':hex(end),'entry4':hex(entry4),
            'map_field':27,'map_archive_index':26,'map_loader':hex(0x80085330),
            'placement_command':hex(placement),'roster_records_before_title':count},
        'map_display':{'flags_address':'0x8014a610','flags_during_title':'0x81b',
            'bit0_setter':'80/0A -> 80086958','static_draw_gate':'80073574 tests bit0, then calls 80073868',
            'limit':'Draw gate is static; this observer did not install a breakpoint inside the GPU map renderer',
            'preserved_regions':preserved},
        'title':{'transfers':transfers,'checkpoint_argument_pointer':'0x801c178b',
            'return_stack':[hex(v) for v in stack],
            'control_span_sha256':sha(ram[0x1c1774:0x1c1790]),
            'commands':[{'opcode_address':hex(a),'opcode':o,'argument':v}for a,o,v in commands],
            'display_job':'76/00 -> 800E4174 -> 8005E258 allocates job; data pointer 801C1790',
            'wait':'69/00 tests and clears indexed signal0; then 0A/0014 delays before return',
            'voice_limit':'No 81/1F in this observed title interval; no waveform or comprehensive audio-path analysis'},
        'title_milestones':title_events,'opening_and_control_milestones':loop_events,
        'visual_checks':visuals,'runs':rows,
        'observation_totals':{'natural_lineage_frames':natural_frames,'checkpoint_replay_frames':replay_frames,
            'all_frames':natural_frames+replay_frames,'natural_runtime_seconds':sum(rows[f'run{i:02}']['wall_seconds']for i in range(1,10)),
            'replay_runtime_seconds':sum(rows[f'run{i:02}']['wall_seconds']for i in (10,11)),
            'all_runtime_seconds':wall,'coverage':'One first-episode path, not eleven independent cases'},
        'replay_matches':{'title_pixels':True,'map_loop_vm_prefix':True},
        'instruction_gates':{hex(a):hex(w)for a,w in gates.items()},
        'limits':['No game modification, original save access, new installation, battle or save command',
            'No all-scenario, branch, skip, load/resume compatibility claim',
            'Controller acceptance is established by command-loop entry and movement-range response; no unique input-enable write is claimed',
            'v3 early-stop address was incorrect and did not fire; run09 ended at its frame bound. Its movement-range state is retained transparently',
            'v4 historical event label said input_poll, but no such event fired in its title-only run. Final source calls it map_command_loop',
            'Public evidence excludes ROM, script payload, dialogue, pictures, sound, RAM and snapshots']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,required=True)
    parser.add_argument('--scenario',type=Path,required=True)
    parser.add_argument('--captures',type=Path,required=True)
    parser.add_argument('--sources',type=Path,default=Path(__file__).parent)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    require(not os.path.lexists(args.output),'Output must be new; no overwrite or symlink')
    require(not any(args.output.resolve()==p.resolve() or p.resolve() in args.output.resolve().parents
                    for p in (args.exe,args.scenario,args.captures)), 'Output aliases or lies inside protected input')
    report = inspect(args.exe,args.scenario,args.captures,args.sources)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x') as handle:
        json.dump(report,handle,ensure_ascii=False,indent=2)
        handle.write('\n')
    print('PASS: F title/map sequence, exact observer sources, natural lineage and bounded checkpoint replays')


if __name__=='__main__':
    main()
