#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import hashlib,struct,json
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'private/project/disc/SLPS_025.30';b=p.read_bytes();base=0x8000f800
if hashlib.sha256(b).hexdigest()!='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319':raise ValueError('source hash mismatch')
def word(a):return struct.unpack_from('<I',b,a-base)[0]
expected={0x8011dc08+0x82*4:0x80088168,0x80122594+3*4:0x80088524,
0x8008853c:0x2443ffff,0x80088540:0x2c620006,0x80088544:0x10400078,
0x80088738:0x90820015,0x8008873c:0x80830007,0x80088740:0x8ca52a38,
0x80088744:0x00431021,0x80088748:0x00021180,0x8008874c:0x90830014,
0x80088750:0x80840006,0x80088754:0x00451021,0x80088758:0x00641821,
0x8008875c:0x00431021,0x80088760:0x90430000,0x80088770:0xa023c13c,
0x80088574:0xa022c13c,0x8008858c:0xa022c13c,
0x800900e0:0x9063c13c,0x800900e8:0x8c42bd28,0x800900ec:0x00031900,
0x800900f0:0x00621821,0x800900f8:0x90690000,0x80090108:0xa029bfa4,
0x8009010c:0x90680001,0x80090134:0xa028bfa5}
for address,want in expected.items():
 if word(address)!=want:raise ValueError('static source instruction mismatch')
print(json.dumps({'static_word_checks':len(expected),'source_sha_authenticated':True,'runtime_execution':False}))

rom=(ROOT/'private/sfc-source/srw3-original.sfc').read_bytes()
if hashlib.sha256(rom).hexdigest()!='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34':raise ValueError('SFC source mismatch')
for offset,expected in [(0x1860,'ad880ecd8a0ef018'),(0x1868,'bf207c7f29c800c98800f00c'),(0x1874,'bf407c7f29ff00c90100d006'),(0x10a5,'8d880e8d8a0e')]:
 if rom[offset:offset+len(expected)//2].hex()!=expected:raise ValueError('SFC movement consumer mismatch')
print('PASS 4 source movement spans; no runtime execution')
