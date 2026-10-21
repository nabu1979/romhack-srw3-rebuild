"""Candidate-only derived source; exact reversible nine block-call insertion."""
from pathlib import Path
import re,hashlib,json
C=Path(__file__).resolve().parent;R=C.parents[1]
SITES=(0x80056e98,0x80056ea4,0x80056e40,0x80056e50,0x80056e5c,0x80056e68,0x80056ec8,0x80056ed4,0x80056f0c)
DECL='extern void srw_map_sound_block(const CPUState*, uint32_t);\n'
def transform(s):
 assert 'srw_map_sound_block' not in s
 original=s;inserts=[];anchor='#include "SLPS_025.30_decls.h"\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+DECL)
 for pc in SITES:
  pat=rf'(block_{pc:08X}:\n.*?#ifdef PSX_ENABLE_BLOCK_CYCLES\n    if \(psx_slice_block\(cpu, 0x{pc:08X}u, [^\n]+\n#endif\n)'
  hits=list(re.finditer(pat,s,re.S));assert len(hits)==1,(hex(pc),len(hits));h=hits[0];call=f'    srw_map_sound_block(cpu, 0x{pc:08X}u);\n';s=s[:h.end()]+call+s[h.end():];inserts.append(call)
 reverse=s.replace(DECL,'')
 for call in inserts:assert reverse.count(call)==1;reverse=reverse.replace(call,'')
 assert reverse==original
 return s
if __name__=='__main__':
 src=R/'private/project/generated/SLPS_025.30_full_116.c';s=src.read_text();out=transform(s);d=C/'generated';d.mkdir(exist_ok=True);(d/src.name).write_text(out)
 m={'input_sha256':hashlib.sha256(s.encode()).hexdigest(),'output_sha256':hashlib.sha256(out.encode()).hexdigest(),'exact_inverse':True,'sites':[hex(x) for x in SITES]};(C/'SOUND_GENERATION.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m))
