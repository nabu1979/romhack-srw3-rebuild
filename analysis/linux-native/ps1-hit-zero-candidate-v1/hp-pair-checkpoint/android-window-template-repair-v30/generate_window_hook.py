"""Derive one private original shard copy; never modify its input."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser();p.add_argument('original',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert a.original.resolve()!=a.output.resolve() and not a.output.exists()
s=a.original.read_text();decl='extern void srw_map_window_template_block(const CPUState* cpu);\n';hook='    srw_map_window_template_block(cpu);\n';header='#include "SLPS_025.30_decls.h"\n';needle='    if (psx_slice_block(cpu, 0x8007152Cu, 12u, 0)) return;\n#endif\n';assert s.count(header)==s.count(needle)==1
out=s.replace(header,header+decl).replace(needle,needle+hook);assert out.replace(decl,'').replace(hook,'')==s;a.output.write_text(out);print(json.dumps({'original_sha256':hashlib.sha256(s.encode()).hexdigest(),'derived_sha256':hashlib.sha256(out.encode()).hexdigest(),'inverse_exact':True,'hook_count':1}))
