#!/usr/bin/env python3
"""Private bounded MAP display adapter; emits game-derived C only privately."""
from pathlib import Path
import hashlib,importlib.util,json,argparse
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def build(dest):
 base=ROOT/'public/ps1-native-route-recipe-v1/prepare.py'
 spec=importlib.util.spec_from_file_location('native_recipe',base);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 out,report=mod.build();name='SLPS_025.30_full_122.c';original=out[name].decode();changed=original
 dispatch='    srw_native_skip_note(cpu, SRW_VISUAL_VM_DISPATCH, _jt_80069AEC, 0u);'
 newdispatch='    if (srw_map_before_dispatch(cpu)) return;\n'+dispatch
 ret='    srw_native_skip_note(cpu, SRW_VISUAL_VM_RETURN, cpu->gpr[2], 0u);'
 newret='    switch (srw_map_after_return(cpu)) {\n    case 2: return;\n    case 1: break;\n    default:\n'+ret+'\n    }'
 assert original.count(dispatch)==2 and original.count(ret)==2
 changed=changed.replace(dispatch,newdispatch).replace(ret,newret)
 assert changed.replace(newdispatch,dispatch).replace(newret,ret)==original
 out[name]=changed.encode()
 h=out['native_notifications.h'].decode();anchor='int srw_native_skip_branch(const struct CPUState*);';assert h.count(anchor)==1
 h=h.replace(anchor,anchor+'\nint srw_map_before_dispatch(struct CPUState*);\nint srw_map_after_return(struct CPUState*);');out['native_notifications.h']=h.encode()
 assert not dest.exists() and ROOT/'private' in dest.resolve().parents
 dest.mkdir(parents=True)
 for n,b in out.items():(dest/n).write_bytes(b)
 report.update(adapter='map-presentation-v1',base_recipe_sha256=sha(base.read_bytes()),outputs={n:sha(b) for n,b in out.items()},runtime_tested=False)
 (dest/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();build(a.output.resolve())
