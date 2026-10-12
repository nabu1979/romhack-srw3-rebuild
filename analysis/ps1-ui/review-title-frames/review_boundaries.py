# SPDX-License-Identifier: MIT
"""Independent read-only audit of two PS1 UI investigations.

Consumes explicitly supplied private inputs. Emits numeric facts and hashes only.
No emulator invocation, game assets, source bytes, images or private paths output.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

THIRD_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
F_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
RANGES = {'pointer_unit':(0x13bd28,4), 'pointer_state':(0x13bd3c,4),
          'pointer_scenario':(0x13bd40,4), 'main_pool':(0x19141c,0x2ebe4),
          'save_input':(0x1c0000,0x1e80), 'save_output':(0x1c6000,0x1e80),
          'result_side0_d4':(0x13c114,2), 'result_side1_d4':(0x13c10c,2),
          'result_special':(0x157428,4)}
TITLE_ALLOW = {'REPORT.md','SHA256SUMS.json','evidence.json','inspect_episode_title.py',
               'observe_phase.lua','run_phase.py','test_episode_title.py','validation.json'}
FRAME_ALLOW = {'REPORT_ja.md','SHA256SUMS','SOURCES.json','frame-evidence.json',
               'inspect_frames.py','publication_manifest.json','test_frames.py','validation.json'}

def check(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def u32(data, offset):
    return int.from_bytes(data[offset:offset+4], 'little')

def read_varint(data, at):
    total = 0
    for count in range(10):
        check(at < len(data), 'Truncated protobuf varint')
        b = data[at]
        at += 1
        if count == 9:
            check(b <= 1, 'Protobuf uint64 overflow')
        total |= (b & 127) << (7 * count)
        if b < 128:
            return total, at
    raise ValueError('Overlong protobuf varint')

def messages(data):
    pos = 0
    found = []
    while pos < len(data):
        tag, pos = read_varint(data, pos)
        field, wire = tag >> 3, tag & 7
        check(field > 0, 'Invalid protobuf field')
        if wire == 0:
            _, pos = read_varint(data, pos)
        elif wire in (1,5):
            pos += 8 if wire == 1 else 4
            check(pos <= len(data), 'Truncated fixed protobuf field')
        elif wire == 2:
            length, pos = read_varint(data, pos)
            check(length <= len(data)-pos, 'Truncated protobuf message')
            found.append((field, data[pos:pos+length]))
            pos += length
        else:
            raise ValueError('Unsupported protobuf wire type')
    return found

def unique_message(data, field):
    values = [value for number,value in messages(data) if number == field]
    check(len(values) == 1, 'Missing or duplicated protobuf message')
    return values[0]

def snapshot_memory(data):
    ram = unique_message(unique_message(data, 3), 1)
    check(len(ram) == 8 * 1024 * 1024, 'Unexpected snapshot memory size')
    return ram

class Exe:
    def __init__(self, data, expected):
        check(digest(data) == expected, 'EXE identity mismatch')
        check(data[:8] == b'PS-X EXE', 'Not a PS-X EXE')
        self.data = data
        self.base = u32(data, 0x18)
        check(self.base == 0x80010000, 'Unexpected EXE load base')
        check(0x800 + u32(data, 0x1c) <= len(data), 'Truncated EXE')
    def read(self, address, size):
        offset = address-self.base+0x800
        check(size >= 0 and 0 <= offset <= len(self.data)-size, 'EXE read out of bounds')
        return self.data[offset:offset+size]
    def word(self, address):
        return int.from_bytes(self.read(address,4), 'little')
    def gate(self, address, value):
        check(self.word(address) == value, 'Instruction gate mismatch at '+hex(address))
    def relative(self, address, width):
        check(width in (2,4), 'Invalid signed transfer width')
        return (address+1+int.from_bytes(self.read(address+1,width),'little',signed=True)) & 0xffffffff

class Bits:
    def __init__(self, source):
        self.source, self.position, self.flags = source, 0, []
    def byte(self):
        check(self.position < len(self.source), 'Compressed input exhausted')
        value = self.source[self.position]
        self.position += 1
        return value
    def bit(self):
        if not self.flags:
            value = self.byte()
            self.flags = [(value >> n)&1 for n in range(7,-1,-1)]
        return self.flags.pop(0)

def decode_lz(source, limit=32768):
    check(limit >= 0, 'Negative output bound')
    stream, result = Bits(source), bytearray()
    while True:
        if stream.bit():
            check(len(result) < limit, 'Output limit')
            result.append(stream.byte())
            continue
        if stream.bit():
            pair = 256*stream.byte()+stream.byte()
            distance = 8192-(pair >> 3)
            count = pair&7
            if count:
                count += 2
            else:
                count = stream.byte()
                if count == 0:
                    return bytes(result), stream.position
                count += 1
        else:
            count = 2*stream.bit()+stream.bit()+2
            distance = 256-stream.byte()
        check(0 < distance <= len(result), 'Invalid compressed back-reference')
        check(len(result)+count <= limit, 'Output limit')
        for _ in range(count):
            result.append(result[len(result)-distance])

def load_assets(exe, atlas, table, templates):
    record = table+exe.word(table)
    tilemap, map_consumed = decode_lz(exe.read(record+4,8192))
    raw, atlas_consumed = decode_lz(exe.read(atlas+4,8192))
    n = int.from_bytes(raw[:2],'big')
    aux = int.from_bytes(raw[2:4],'big')
    palette = list(struct.unpack('>'+str(n)+'H',raw[4:4+n*2]))
    packed = raw[4+2*n+aux:]
    check(tilemap[10:12] == bytes([40,8]) and len(tilemap) == 656, 'Map geometry')
    start = int.from_bytes(tilemap[4:8],'big')-4
    check(start == 16 and len(packed) == 16384 and aux == 512, 'Asset layout')
    cells = list(struct.unpack('>320H',tilemap[start:]))
    return dict(cells=cells,palette=palette,packed=packed,
                templates=[exe.read(a,30) for a in templates],
                hashes={'atlas':digest(raw),'map':digest(tilemap)},
                consumed={'atlas':atlas_consumed,'map':map_consumed})

def render(cells, palette, packed):
    """RGB555 and None for transparent pixels, no image is materialized."""
    check(len(cells) == 320, 'Wrong cell count')
    out = []
    for y in range(64):
        for x in range(320):
            cell = cells[(y//8)*40+x//8]
            tile, bank = cell & 4095, cell >> 12
            offset = tile*32+(y&7)*4+(x&7)//2
            check(offset < len(packed), 'Tile outside atlas')
            indices = packed[offset]
            index = (indices>>4) if x%2 == 0 else (indices&15)
            check(bank*16+index < len(palette), 'Palette outside bounds')
            out.append(None if not tile or not index else palette[bank*16+index]&32767)
    return out

def verify_events(events):
    check([e['seq'] for e in events] == list(range(1,len(events)+1)), 'Event sequence')
    check(all(a['frame'] <= b['frame'] and a['cycles'] <= b['cycles'] for a,b in zip(events,events[1:])), 'Event chronology')
    check(all(e['selector'] == 1 for e in events), 'Wrong scenario selector')
    def one(kind):
        matches = [e for e in events if e['kind'] == kind]
        check(len(matches) == 1, 'Expected one '+kind)
        return matches[0]
    start = one('snapshot_restored')
    check((start['frame'], start['vm_argument_pc'], start['vm_opcode']) == (0,0x801c1825,0x69), 'Restore VM checkpoint')
    enqueue = one('title_sound_enqueue')
    check((enqueue['frame'],enqueue['cpu_pc'],enqueue['command']) == (140,0x80055410,0x0d017001), 'Title sound request')
    idle = one('title_audio_wait_pass')
    check((idle['frame'],idle['cpu_pc'],idle['vm_argument_pc']) == (223,0x800dcfac,0x801c1829), 'Sound idle observation')
    check((idle['audio_flag'],idle['audio_pending'],idle['audio_state']) == (0,0,2), 'Shared sound/CD idle predicate')
    expected_fetches = [(0x801c1826,0x81,140),(0x801c1828,0x62,140),
                        (0x801c182a,0x6a,223),(0x801c182c,0x69,223),
                        (0x801c182e,0x70,274),(0x801c1831,8,290),(0x80010c8c,0x80,301)]
    for pc,opcode,frame in expected_fetches:
        hits = [e for e in events if e['kind']=='selected_vm_fetch' and e['fetch_pc']==pc]
        check(len(hits)==1 and (hits[0]['fetch_opcode'],hits[0]['frame'])==(opcode,frame), 'Expected title VM transition')
    check(one('complete')['frame']==900 and events[-1]['kind']=='complete', 'Natural replay incomplete')
    check(not any(e['kind']=='map_loader' for e in events), 'Unexpected observed map-loader hit')
    summaries = {}
    for label,span,count in [('placement_builder',(605,607),16),('existing_placement',(887,888),9)]:
        rows = [e for e in events if e['kind']=='exec_summary' and e['label']==label]
        total = sum(e['count'] for e in rows)
        check(rows and total==count and (min(e['first_frame'] for e in rows),max(e['last_frame']for e in rows))==span, 'Placement summary mismatch')
        summaries[label]={'count':total,'frames':list(span)}
    return {'event_count':len(events),'voice_request_frame':140,'shared_idle_frame':223,
            'display_wait_exit_frame':274,'overlay_return_opcode_frame':290,
            'original_vm_resume_frame':301,'complete_frame':900,'placement':summaries}

def verify_public(directory, allow):
    files = {p.name for p in directory.iterdir() if p.is_file()}
    check(files == allow, 'Public allowlist mismatch')
    check(not any(p.is_symlink() or p.is_dir() for p in directory.iterdir()), 'Unexpected link or directory')
    for name in allow:
        data = (directory/name).read_bytes()
        text = data.decode('utf-8')
        check('\x00' not in text and re.search(r'/(workspace|home|tmp|root)/', text) is None, 'Private path or binary data in public artifact')
    return {name:file_hash(directory/name) for name in sorted(allow)}

def audit(args):
    paths = {'third_exe':args.exe,'f_exe':args.f_exe,'map_ram':args.ram,'map_pixels':args.pixels,
             'raw_disc':args.disc,'cue':args.cue,'bios':args.bios,'f_scenario':args.f_scenario}
    before = {label:file_hash(path) for label,path in paths.items()}
    third = Exe(args.exe.read_bytes(),THIRD_SHA)
    f = Exe(args.f_exe.read_bytes(),F_SHA)
    check(before['f_scenario']=='eedef2c4db11c52c638f22f4e8292117175ec701b8feffb7a2f28acc24ae23aa' and args.f_scenario.stat().st_size==705784, 'F scenario identity')
    title_hashes = verify_public(args.title_public,TITLE_ALLOW)
    frame_hashes = verify_public(args.frame_public,FRAME_ALLOW)
    title_manifest = json.loads((args.title_public/'SHA256SUMS.json').read_text())
    check(title_manifest == {n:h for n,h in title_hashes.items() if n!='SHA256SUMS.json'}, 'Title SHA manifest')
    manifest = json.loads((args.frame_public/'publication_manifest.json').read_text())
    check(set(manifest['allowlist'])==FRAME_ALLOW, 'Frame declared allowlist')
    for row in manifest['files']:
        check(row['sha256']==frame_hashes[row['path']] and row['bytes']==(args.frame_public/row['path']).stat().st_size, 'Frame manifest hash/size')
    for line in (args.frame_public/'SHA256SUMS').read_text().splitlines():
        h,name = line.split(maxsplit=1)
        check(frame_hashes[name]==h, 'Frame checksum manifest')
    snapshot_rows = {}
    title_ram = None
    for number in (3,4,5,7,8):
        folder = args.replay / ('run%02d'%number)
        snapshot = folder/'final.snapshot'
        ram = snapshot_memory(snapshot.read_bytes())
        check(ram[0x54274:0x542b4] == third.read(0x80054274,64), 'Snapshot code identity')
        for label,(at,size) in RANGES.items():
            check((folder/('final-'+label+'.range')).read_bytes()==ram[at:at+size], 'Snapshot RAM slice identity')
        depth = u32(ram,0x13bf98)
        check(depth<=16, 'VM stack depth')
        snapshot_rows['run%02d'%number] = {'sha256':file_hash(snapshot),'ram_slice_matches':9,
            'vm_pc':hex(u32(ram,0x13bf78)),'opcode':hex(u32(ram,0x13bf7c)),
            'return_stack':[hex(u32(ram,0x150d08+4*n)) for n in range(depth)]}
        if number==4:
            title_ram=ram
    check((snapshot_rows['run04']['vm_pc'],snapshot_rows['run04']['opcode'])==('0x801c1825','0x69'), 'Snapshot title VM checkpoint')
    check(snapshot_rows['run04']['return_stack']==['0x80010c8c','0x801c02ce','0x801c0756'], 'Title VM return stack')
    transfers=[]
    for pc,width,opcode,target in [(0x80010c87,4,6,0x80010b6c),(0x80010b6e,2,3,0x80010b76),(0x80010b79,4,4,0x801c0000)]:
        check(third.read(pc,1)==bytes([opcode]) and third.relative(pc,width)==target, 'Signed VM transfer')
        transfers.append({'pc':hex(pc),'signed_width':width,'target':hex(target)})
    sequence=[(0x801c1824,0x69,0x14),(0x801c1826,0x81,0x1f),(0x801c1828,0x62,1),
              (0x801c182a,0x6a,0x15),(0x801c182c,0x69,0),(0x801c182e,0x70,0x47),(0x801c1831,8,None)]
    for address,op,arg in sequence:
        check(title_ram[address&0x1fffff]==op, 'Title overlay opcode')
        if arg is not None:
            check(title_ram[(address&0x1fffff)+1]==arg, 'Title overlay parameter')
    title_words={0x800a5be0:0x3c050d01,0x800a5be4:0x3c038014,0x800a5be8:0x8c63bd3c,
        0x800a5bf4:0x90630012,0x800a5bf8:0x24422874,0x800a5c04:0x34a57000,
        0x800a5c08:0x0c015504,0x800a5c0c:0x00852025,
        0x800dcf70:0x3c028015,0x800dcf74:0x904265f9,0x800dcf7c:0x1440000c,
        0x800dcf84:0x3c038015,0x800dcf88:0x24620d50,0x800dcf8c:0x8c420004,
        0x800dcf94:0x14400006,0x800dcf9c:0x8c630d50,0x800dcfa0:0x24020002,
        0x800dcfa4:0x14620002,0x800dcfac:0x24026001,
        0x80056c4c:0x0c0162f2,0x80056ba8:0x00031202,0x80056bac:0x3048ffff,0x80056bb0:0x306500ff,
        0x80058c10:0x24030002,0x80058c14:0xac430004,
        0x8011d068:0x80056b94,0x8011d1ac:0x80010158}
    for address,value in title_words.items():
        third.gate(address,value)
    check(third.read(0x80010158,12)==b'\\VOICE2.STR\0' and third.read(0x80122875,1)==b'\1', 'Title voice resource and selector')
    events_path=args.resume/'events.jsonl'
    events=[json.loads(line) for line in events_path.read_text().splitlines()]
    title_result=verify_events(events)
    runtime=json.loads((args.resume/'run.json').read_text())
    check(runtime['returncode']==0 and runtime['timed_out'] is False and runtime['inputs_unchanged'] is True, 'Runtime safety record')
    check(runtime['actions']==[] and runtime['frames_bound']==900 and runtime['snapshot_restore'] is True, 'Natural resume bounds')
    check(runtime['observer_sha256']==title_hashes['observe_phase.lua'], 'Captured observer identity')
    check(runtime['input_sha256']['snapshot']==snapshot_rows['run04']['sha256'], 'Restored snapshot identity')
    for label in ('cue','bios'):
        check(before[label]==runtime['input_sha256'][label], 'Runtime original identity')
    check(before['raw_disc']==runtime['input_sha256']['bin'], 'Runtime original disc identity')
    check(file_hash(args.resume/'initial.pixels')==file_hash(args.replay/'run04/final.pixels'), 'Restore pixel identity')
    for number in (300,600,900):
        check(file_hash(args.resume/('frame-%04d.pixels'%number))==file_hash(args.replay/'run05'/('frame-%04d.pixels'%number)), 'Old/new natural replay pixels')
    for label in ('card1','card2'):
        check(file_hash(args.replay/'run04'/('new-'+label+'.mcd'))==runtime['input_sha256'][label], 'Available baseline card identity')
    a=load_assets(third,0x8003703c,0x80036ea8,(0x80035370,0x8003538e))
    b=load_assets(f,0x80036bac,0x80036a18,(0x80034f0b,0x80034f29))
    check(a['templates']==b['templates'], 'Corresponding game templates')
    for template,y,layer in zip(a['templates'],(19,1),(0,1)):
        check(template[15:19]==bytes([0xf5,0,0,y]) and template[22:25]==bytes([0xfc,7,y+1]) and template[27:30]==bytes([0xfe,layer,0xff]), 'Template geometry fields')
    frame_words={0x8006a338:0x8c847038,0x8006a34c:0x0c01514e,0x8006a350:0x24840004,
        0x8006a370:0x0c01e213,0x8006a384:0x0c01e221,0x8006a388:0x24060010,
        0x8006a39c:0x8c84bd24,0x8006a3a8:0x24841200,
        0x8006a3dc:0x240203c0,0x8006a3e4:0x24020100,0x8006a3ec:0x24020040,0x8006a3f4:0x24020070,
        0x80070728:0x8c846ea4,0x8007072c:0x0c01a5ef,0x80070734:0x24440004,0x80070738:0x0c01514e,
        0x8007086c:0xa4450870,0x80070898:0x258c0050,
        0x80071564:0x30440fff,0x800715b4:0x00021302,0x800715c4:0x94420244,
        0x800715d0:0xa6220000,0x800715e0:0x2a620028,0x800715f0:0x2aa2001c,
        0x80078868:0x34420080,0x800788bc:0xa4800000,
        0x800789d4:0x00021902,0x800789d8:0x3042000f,0x800789dc:0x00021100}
    for address,value in frame_words.items():
        third.gate(address,value)
    for address,value in {0x80068adc:0x0c014cea,0x80068b6c:0x240203c0,0x80068b74:0x24020100,0x80068b7c:0x24020040,0x80068b84:0x24020070}.items():
        f.gate(address,value)
    check(third.word(0x80036ea4)==0x80036ea8 and third.word(0x80037038)==0x8003703c, 'Map/atlas source consumer pointers')
    check(third.word(0x8011dd50+0xf5*4)==0x8007043c, 'F5 dispatch pointer')
    table=third.word(0x80034044)
    check([table+4*i+third.word(table+4*i)for i in (4,5)]==[0x80035370,0x8003538e], 'Template index 4/5 source resolution')
    sources=json.loads((args.frame_public/'SOURCES.json').read_text())
    for span in sources['static_code_spans']:
        start,end=int(span['start'],16),int(span['end_exclusive'],16)
        check(digest(third.read(start,end-start))==span['sha256'], 'Static consumer span identity')
    ram=args.ram.read_bytes()
    check(len(ram)==2097152 and before['map_ram']=='ad124fc3ab53973489ad653182848f57c36126b6ecf0fcc92b4929ba218b1318', 'Existing RAM identity')
    check(list(struct.unpack_from('<320H',ram,0x1545f8))==a['cells'], 'RAM map cells')
    palette_address=u32(ram,0x13bd24)+0x1200
    normalized=[0 if i%16==0 else (value|32768) for i,value in enumerate(a['palette'])]
    check(list(struct.unpack_from('<176H',ram,palette_address&0x1fffff))==normalized, 'RAM CLUT transform')
    capture=args.pixels.read_bytes()
    check(len(capture)==148480 and before['map_pixels']=='559269dd98087461db07608d4b3dbbfced0a650a49a1d03366012c0d38a6ef7f', 'Existing pixels identity')
    third_pixels=render(a['cells'],a['palette'],a['packed'])
    f_pixels=render(b['cells'],b['palette'],b['packed'])
    hybrid=render(b['cells'],a['palette'],a['packed'])
    border=[y*320+x for y in range(64) for x in range(320) if y<8 or y>=56 or x<8 or x>=312]
    matched=sum(third_pixels[i] is not None and third_pixels[i]==(int.from_bytes(capture[(152*320+i)*2:(152*320+i)*2+2],'little')&32767) for i in border)
    check(matched==5888, 'Original frame reconstruction mismatch')
    ids={v&4095 for v in b['cells']}
    used={c for tile in ids for byte in b['packed'][tile*32:tile*32+32] for c in (byte>>4,byte&15)}
    different_tiles=sum(a['packed'][i*32:i*32+32]!=b['packed'][i*32:i*32+32] for i in ids)
    different_opaque=sum((a['palette'][i]&32767)!=(b['palette'][i]&32767)for i in used-{0})
    hybrid_differences=sum(x!=y for x,y in zip(f_pixels,hybrid))
    check(len(ids)==23 and different_tiles==23 and different_opaque==15, 'F tile/CLUT comparison')
    check(hybrid_differences==20480 and all(f_pixels[i]!=hybrid[i]for i in border), 'Map-only rendering counterexample')
    check({v>>12 for v in b['cells']}=={0}, 'F palette bank')
    check(max(ids)<32*14, 'Referenced tile outside uploaded 112 rows')
    after={label:file_hash(path)for label,path in paths.items()}
    check(before==after, 'Original inputs changed during audit')
    for name,row in snapshot_rows.items():
        check(file_hash(args.replay/name/'final.snapshot')==row['sha256'], 'Original snapshot changed during audit')
    check(title_hashes==verify_public(args.title_public,TITLE_ALLOW) and frame_hashes==verify_public(args.frame_public,FRAME_ALLOW), 'Public artifacts changed during audit')
    return {'status':'passed','scope':'Independent read-only audit; no new emulator run, installation, patch or repository write',
        'input_sha256':before,'inputs_unchanged':True,
        'title':{'snapshots':snapshot_rows,'snapshot_slice_matches':45,'signed_transfers':transfers,
                 'runtime':title_result,'events_sha256':file_hash(events_path),'static_word_gates':len(title_words),
                 'observer_identity_match':True,'prior_replay_pixel_matches':[300,600,900]},
        'frames':{'corresponding_template_pairs_equal':2,'source_hashes':{'srw3':a['hashes'],'f':b['hashes']},
                  'map_cells_changed':sum(x!=y for x,y in zip(a['cells'],b['cells'])),
                  'ram_map_cells_equal':320,'ram_palette_words_equal':176,'original_border_pixels_equal':matched,
                  'f_referenced_tiles':len(ids),'same_index_tile_differences':different_tiles,
                  'used_opaque_palette_differences':different_opaque,'map_only_pixel_differences':hybrid_differences,
                  'map_only_border_pixel_differences':len(border),
                  'f_transparent_pixels_in_comparison':sum(value is None for value in f_pixels),
                  'comparison_representation':'RGB555 low 15 bits; transparent pixels use a distinct None sentinel',
                  'static_word_gates':len(frame_words)+5,
                  'vram_upload_rectangle_static':[960,256,64,112],
                  'dynamic_vram_capture_checked':False},
        'reviewed_public_files':{'title':title_hashes,'frames':frame_hashes},
        'limits':['Visual sequence was manually checked against private existing contact sheets; images are not output',
                  'Sound request and shared idle do not verify waveform or spoken contents',
                  'Exact input-release write/frame and F internal event ordering remain unverified',
                  'Map-only comparison is a static RGB555/transparent-sentinel rendering, not an F runtime screenshot',
                  'Upper-template execution and shared atlas users/lifetime outside the captured frame remain unverified',
                  'Runtime before/after immutability uses the recorded safety result; current originals independently match its hashes']}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('exe','f-exe','f-scenario','ram','pixels','disc','cue','bios','replay','resume','title-public','frame-public','output'):
        parser.add_argument('--'+key,required=True,type=Path)
    args=parser.parse_args()
    check(not args.output.exists() and not args.output.is_symlink(), 'Output must be new')
    for key,value in vars(args).items():
        if key!='output':
            check(args.output.resolve()!=value.resolve() and value.resolve() not in args.output.resolve().parents, 'Output aliases or lies within a protected input')
    result=audit(args)
    with args.output.open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print('PASS: independent title chronology and frame reconstruction; original hashes unchanged')

if __name__=='__main__':
    main()
