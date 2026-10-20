#!/usr/bin/env python3
"""Read an existing private test state; create only private host-test fixtures."""
from pathlib import Path
import struct,zlib,hashlib,json,argparse
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('state',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
state=a.state.resolve();out=a.output.resolve()
if ROOT/'private' not in state.parents or ROOT/'private' not in out.parents:raise ValueError('private paths only')
b=state.read_bytes();offset=36;sections={}
for _ in range(struct.unpack_from('<I',b,28)[0]):
 tag,flags,size=struct.unpack_from('<IIQ',b,offset);data=b[offset+16:offset+16+size];offset+=16+size
 if len(data)!=size:raise ValueError('truncated')
 if tag in (2,8):sections[tag]=zlib.decompress(data[4:]) if flags&1 else data
r,v=sections[2],sections[8]
if len(r)!=0x200000 or len(v)!=0x100000:raise ValueError('unsupported state dimensions')
cache=b''.join(v[(y*1024+832)*2:(y*1024+918)*2]for y in range(256))
pixels=b''.join(v[(y*1024+340)*2:(y*1024+364)*2]for y in range(224,240))
out.mkdir(parents=True,exist_ok=True)
for name,data in [('ram',r),('cache',cache),('pixels',pixels)]:
 path=out/f'metadata-{name}.bin'
 if path.exists() and path.read_bytes()!=data:raise ValueError('different existing fixture: '+str(path))
 path.write_bytes(data)
print(json.dumps({'state_sha256':hashlib.sha256(b).hexdigest(),'descriptor_sha256':hashlib.sha256(cache[0x7de6:0x7ed4]).hexdigest(),'palette_sha256':hashlib.sha256(cache[0x64c0:0x66e0]).hexdigest(),'pixels_sha256':hashlib.sha256(pixels).hexdigest()},indent=2))
