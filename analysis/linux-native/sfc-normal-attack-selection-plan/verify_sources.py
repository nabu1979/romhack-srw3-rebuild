#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Static source verification. No guest execution, saved state, or runtime capture."""
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = 0x8000F800


def read_map_effect(path):
    """Read one authenticated ISO9660 resource in memory; never extract it to disk."""
    with path.open('rb') as stream:
        size = path.stat().st_size
        def extent(lba, count):
            if lba < 0 or count < 0 or count > 1024 * 1024 or (lba + (count + 2047)//2048) * 2352 > size:
                raise ValueError('disc extent bounds')
            chunks = []
            for sector in range(lba, lba + (count + 2047)//2048):
                stream.seek(sector * 2352)
                raw = stream.read(2352)
                if len(raw) != 2352 or raw[15] != 2 or raw[16:20] != raw[20:24] or raw[18] & 0x20:
                    raise ValueError('unsupported raw sector')
                chunks.append(raw[24:2072])
            return b''.join(chunks)[:count]
        def dual32(raw, start):
            little = int.from_bytes(raw[start:start+4], 'little')
            if little != int.from_bytes(raw[start+4:start+8], 'big'):
                raise ValueError('ISO both-endian disagreement')
            return little
        def record(raw):
            if len(raw) < 34 or raw[0] != len(raw) or 33 + raw[32] > len(raw) or raw[1] or raw[25] & 0x80:
                raise ValueError('unsupported ISO directory record')
            return dual32(raw, 2), dual32(raw, 10), raw[25], raw[33:33+raw[32]]
        pvd = extent(16, 2048)
        if pvd[:7] != b'\x01CD001\x01' or pvd[128:132] != b'\x00\x08\x08\x00':
            raise ValueError('ISO primary volume')
        directory = record(pvd[156:156+pvd[156]])
        for name in (b'THIRD', b'MAP_EFF.BIN;1'):
            if not directory[2] & 2:
                raise ValueError('ISO parent is not a directory')
            raw = extent(directory[0], directory[1])
            matches = []
            offset = 0
            while offset < len(raw):
                length = raw[offset]
                if not length:
                    offset = ((offset // 2048) + 1) * 2048
                    continue
                if offset + length > len(raw) or offset % 2048 + length > 2048:
                    raise ValueError('ISO record crosses sector')
                entry = record(raw[offset:offset+length])
                if entry[3] == name:
                    matches.append(entry)
                offset += length
            if len(matches) != 1:
                raise ValueError('missing or duplicate resource')
            directory = matches[0]
        if directory[2] & 2:
            raise ValueError('resource is a directory')
        return directory[:2], extent(directory[0], directory[1])


def verify(root=ROOT, map_override=None):
    pins = json.loads((HERE / 'source-pins.json').read_text())
    checks = 0
    def need(ok, label):
        nonlocal checks
        checks += 1
        if not ok:
            raise ValueError(label)
    for name, digest in pins['files'].items():
        need(hashlib.sha256((root/name).read_bytes()).hexdigest() == digest, 'source identity: ' + name)
    boot = (root/'private/project/disc/SLPS_025.30').read_bytes()
    where, resource = read_map_effect(root/'private/decoded/SRW3_UI_20261013.bin')
    if map_override is not None:
        resource = map_override(resource)
    need(where == (232428, 53889), 'resource ISO extent')
    need(hashlib.sha256(resource).hexdigest() == pins['map_effect']['sha256'], 'resource identity')
    def data(a, n):
        need(BASE <= a and n >= 0 and a-BASE+n <= len(boot), 'BOOT bounds')
        return boot[a-BASE:a-BASE+n]
    def word(a):
        return int.from_bytes(data(a,4), 'little')
    def command(a,*parts):
        need(tuple(data(a,len(parts))) == parts, 'BOOT command')
    def rel(a,target,width=2):
        need(a + int.from_bytes(data(a,width),'little',signed=True) == target, 'BOOT relative target')
    def rc(a,*parts):
        need(a >= 0 and a+len(parts) <= len(resource), 'resource bounds')
        need(tuple(resource[a:a+len(parts)]) == parts, 'resource command')
    def rr(a,target,width=2):
        need(a >= 0 and a+width <= len(resource), 'resource relative bounds')
        need(a + int.from_bytes(resource[a:a+width],'little',signed=True) == target, 'resource relative target')
    def imm(a,op,rs,rt,val):
        w=word(a)
        need((w>>26,(w>>21)&31,(w>>16)&31,w&65535)==(op,rs,rt,val&65535), 'MIPS immediate')
    def shift(a,src,dst,n,fn=0):
        w=word(a)
        need((w>>26,(w>>21)&31,(w>>16)&31,(w>>11)&31,(w>>6)&31,w&63)==(0,0,src,dst,n,fn), 'MIPS shift')
    def jal(a,target):
        w=word(a)
        need(w>>26 == 3 and ((a+4)&0xF0000000)|((w&0x3FFFFFF)<<2)==target, 'MIPS call')
    for x in pins['boot_spans']:
        a,e=int(x['begin'],16),int(x['end_exclusive'],16)
        need(hashlib.sha256(data(a,e-a)).hexdigest()==x['sha256'], 'BOOT span: '+x['name'])
    for x in pins['resource_spans']:
        a,e=int(x['begin_offset'],16),int(x['end_offset_exclusive'],16)
        need(0<=a<e<=len(resource), 'resource span bounds')
        need(hashlib.sha256(resource[a:e]).hexdigest()==x['sha256'], 'resource span: '+x['name'])
    # Original dispatch and independent selector-to-file mapping.
    for op,target in [(0x81,0x800A44A4),(0x89,0x800934F4),(0x76,0x800DD1D0),(0x69,0x800DD0D8),(0x7C,0x800DECA0)]:
        need(word(0x8011DC08+4*op)==target, 'primary dispatch')
    for table,sub,target in [(0x80122760,1,0x80093A9C),(0x80122760,2,0x80093BC4),
                             (0x801228EC,1,0x800A44F4),(0x801228EC,3,0x800A4668),(0x801228EC,5,0x800A48C0),
                             (0x801228EC,0x1B,0x800A59E0),(0x80123584,0,0x800DD214),(0x801236A8,0,0x800DECE4)]:
        need(word(table+4*sub)==target, 'subcommand dispatch')
    filename=word(0x8011D138+22*4)
    need(filename==0x80010188, 'selector 22 filename pointer')
    need(data(filename,19)==b'\\THIRD\\MAP_EFF.BIN\0', 'selector 22 filename')
    imm(0x8005934C,9,2,2,-11976);shift(0x80059350,3,3,2)
    imm(0x80059358,35,3,2,0)
    # 89/01 high nibble selects source, low nibble selects actor slot.
    imm(0x80093AB0,12,2,7,15);imm(0x80093AB4,12,2,2,240)
    imm(0x80093AC4,9,6,6,-16388);imm(0x80093B04,40,6,2,0)
    imm(0x80093B14,36,3,3,-16068);imm(0x80093B1C,40,2,3,0)
    # 89/02 menu-derived entry >> 1 writes C0AC + parameter; FC/FD special.
    imm(0x80093BE0,9,4,2,4);imm(0x80093BE8,11,2,2,2)
    imm(0x80093C4C,9,5,5,-16212);imm(0x80093C6C,37,3,2,0)
    shift(0x80093C74,2,2,1,2);imm(0x80093C78,40,4,2,0)
    # Weapon confirmation and primary/target writers, not screen row guesses.
    for a,parts in [(0x80011BA5,(0x12,)),(0x80011BBE,(5,)),(0x80011BC1,(0x12,)),
                    (0x80011B4B,(0x89,2,2)),(0x80011B4E,(0x85,3,0)),
                    (0x80011BCC,(0x89,2,0)),(0x80011BCF,(0x82,1,1)),(0x80011BD2,(0x85,3,3)),
                    (0x80011BFA,(0x88,1,0x21)),(0x80011BFD,(0x11,1)),(0x80011BFF,(5,)),
                    (0x80011C02,(0x12,)),(0x80011C29,(0x88,2,0)),(0x80011C2C,(0x88,3,2)),
                    (0x80011C3C,(0x88,1,0x20)),(0x80011C4F,(0x85,3,1)),
                    (0x80011CCD,(0x82,1,0)),(0x80011CD0,(0x89,1,0x11)),(0x80011CD3,(0x82,3,1)),
                    (0x80011CD6,(0x90,3)),(0x80011CD8,(0x81,3,1,3,0)),(0x80011CE1,(6,)),
                    (0x80011CE9,(0x82,3,2)),(0x80011CEC,(0x90,3)),(0x80011DC7,(0x0A,1,0)),
                    (0x80011DCA,(0x52,)),(0x80010B6C,(0x11,0)),(0x80010B76,(0x81,0x1B,0)),(0x80010B79,(4,))]:
        command(a,*parts)
    for a,target,width in [(0x80011BA6,0x80011BAC,2),(0x80011BBF,0x80011B31,2),
                           (0x80011BC4,0x80011BCC,2),(0x80011B53,0x80011B5E,2),
                           (0x80011BD5,0x80011BFA,2),(0x80011C00,0x800119C0,2),
                           (0x80011C05,0x80011C29,2),(0x80011C31,0x80011C3C,2),
                           (0x80011C52,0x80011CCD,2),(0x80011CE2,0x80010B6C,4),
                           (0x80010B6F,0x80010B76,2),(0x80010B7A,0x801C0000,4)]:
        rel(a,target,width)
    # VRAM round-trip. Size is rectangle capacity, not resource file length.
    imm(0x800A59EC,9,0,2,918);imm(0x800A59F4,9,0,2,106);imm(0x800A59FC,9,0,2,256)
    jal(0x800A5A1C,0x80104DD8);jal(0x800A5A3C,0x80104D78)
    imm(0x800A5A34,9,0,5,22);imm(0x800A5A54,15,0,2,0x801C)
    imm(0x800A5A5C,15,0,2,0x801D);jal(0x800A5A6C,0x8005865C)
    imm(0x800A5A78,13,0,2,0xD002)
    # Count/record identity and special return stack from 81/01.
    imm(0x800A5C20,37,28,2,1014);imm(0x800A5C2C,41,28,2,1014)
    shift(0x800A5C38,2,2,3);imm(0x800A5C40,41,2,4,4);imm(0x800A5C44,41,2,5,6);imm(0x800A5C4C,43,2,6,0)
    imm(0x800A4A70,40,1,2,-16068);imm(0x800A4AA4,12,2,2,4);imm(0x800A4AB8,40,1,2,-16068)
    imm(0x800A455C,9,2,2,-1);imm(0x800A4560,41,28,2,1014)
    imm(0x800A4570,13,2,2,0x5001);imm(0x800A4598,43,1,3,-16488);imm(0x800A4614,43,7,6,0)
    # Main VM resource path for one ordinary ID-3 record (not whole resource).
    for a,parts in [(0,(0x12,)),(5,(0x11,0)),(7,(0x85,0x13,0)),(0x0E,(0x81,0x1D,0)),
                    (0x11,(0x7C,0)),(0x19,(0x7B,0)),(0x1B,(0x81,0)),(0x21,(0x82,1,0)),
                    (0x24,(0x85,0x13,0)),(0x2B,(0x81,5)),(0x2D,(5,)),(0x30,(0x81,1)),
                    (0x334,(0x85,0x14)),(0x341,(0x82,0,1)),(0x344,(0x0A,2,0)),(0x347,(8,)),
                    (0x3BB,(6,)),(0x3C0,(8,)),(0x141A,(0x7C,0)),(0x1422,(0x7C,0)),
                    (0x142A,(0x76,0)),(0x1436,(0x69,0)),(0x1438,(0x0A,1,0)),(0x143B,(8,)),
                    (0x2CE,(0x12,)),(0x304,(0x81,0x1C)),(0x306,(0x7B,1)),(0x308,(0x12,)),
                    (0x317,(0x80,0,3)),(0x320,(0x80,5)),(0x32B,(0x82,1,1)),(0x333,(8,))]:
        rc(a,*parts)
    for a,target,width in [(1,5,2),(0x0C,0x0E,2),(0x29,0x2B,2),(0x2E,0x334,2),
                           (0x32,0x24,2),(0x34,0x2CE,2),(0x3E,0x3BB,2),(0x40,0x3BB,2),
                           (0x3BC,0x141A,4),(0x1433,0x143C,2),(0x2CF,0x304,2),(0x309,0x317,2)]:
        rr(a,target,width)
    # 76/00 enqueues script in renderer's task records, 69 waits on bit 0.
    jal(0x800DD2AC,0x8005F2B4);imm(0x800DD2B8,9,0,2,0x600B)
    imm(0x8005F304,43,3,14,524);imm(0x8005F320,10,8,2,32)
    jal(0x800DD0EC,0x8005C550);jal(0x800DD10C,0x8005C4E8)
    imm(0x800DD114,9,0,2,0x6001)
    return {'checks': checks, 'resource_verified': True, 'native_ready': False,
            'runtime_capture': False, 'source_only': True}

if __name__ == '__main__':
    print(json.dumps(verify(), sort_keys=True))
