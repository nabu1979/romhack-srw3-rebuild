"""Render only the six selected original-font names to a PRIVATE PBM image.
This recreates private visual evidence from an owned ROM; do not publish the image.
Uses only Python's standard library. It is not a game screenshot or UI emulator.
"""
import argparse
from pathlib import Path
from name_evidence import load_rom,evidence
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--private-output',required=True);a=p.parse_args()
d=load_rom(a.rom);e=evidence(d);rows=e['selected_names'];scale=4;width=max(len(bytes.fromhex(n['string_bytes']))for n in rows)*8*scale;height=len(rows)*20*scale
pixels=bytearray(width*height);base=int(e['font']['base_file'],16)
for row,n in enumerate(rows):
    for col,c in enumerate(bytes.fromhex(n['string_bytes'])):
        for y,b in enumerate(d[base+c*16:base+(c+1)*16]):
            for x in range(8):
                if b&(128>>x):
                    for dy in range(scale):
                        o=(row*20*scale+y*scale+dy)*width+col*8*scale+x*scale;pixels[o:o+scale]=bytes([1])*scale
out=Path(a.private_output);out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w')as f:
    f.write(f'P1\n# selected names, private source-font extraction\n{width} {height}\n')
    for y in range(height):f.write(' '.join(str(v)for v in pixels[y*width:(y+1)*width])+'\n')
print('Row order:',', '.join(n['label']for n in rows))
