# SPDX-License-Identifier: MIT
"""Self-authored GTE + MFC2 load-delay input, no SDK or copyrighted ROM."""
from pathlib import Path
import struct,json,hashlib
root=Path(__file__).resolve().parent;base=0x80012000
records=[]
for name,op in [('rtps',0x4a180001),('nclip',0x4b400006)]:
 # GTE command; two nops; MFC2 t0,MAC0; two reads; nop; done loop.
 words=[op,0,0,0x4808c000,0x01001021,0x01001821,0,0x08004807,0]
 payload=bytearray(0x800);struct.pack_into('<'+'I'*len(words),payload,0,*words)
 h=bytearray(0x800);h[:8]=b'PS-X EXE'
 for off,val in [(0x10,base),(0x18,base),(0x1c,len(payload)),(0x30,0x801ffff0)]:struct.pack_into('<I',h,off,val)
 exe=h+payload;(root/f'fixtures/gte-{name}.exe').write_bytes(exe)
 records.append({'name':name,'sha256':hashlib.sha256(exe).hexdigest(),'entry':base,'done':base+28,'words':words})
(root/'fixtures/gte-fixtures.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(records,indent=2))
