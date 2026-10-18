#!/usr/bin/env python3
"""Replace only the authored clock budget API; retain the existing sampler."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PINS={'private/visual-cd-wait-native-v1/runtime/src/psx_cycles.c': '3e7c61d9484ac0ac7b52f1194793d18b89875f83edf20b7e59aba00a20f82ac7', 'public/visual-skip-cd-wait-v1/clock_api.inc': '3efcd9134635419eac278feb2d820278a7499df9e07f45f37209583aac14262d', 'private/psxrecomp-visual-wait-v3/runtime/src/guest_cycle_profile.c': '17a8efd280ebcbf100a4ffd4587c2516bb005cd05282ed473273cc06c1c6300d', 'private/psxrecomp-visual-wait-v3/runtime/src/debug_server.c': 'd33dbc7e7669bf8463744d46c8fce706f1b16fd836eb617739fe239fb7922379'}
AUTHOR='eac11f281c172b061900f094487a89afb854c540e4f53f8142eebdecfc81fade'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,m):
 if not x:raise ValueError(m)
def prepare(source):
 for n,h in PINS.items():require(sha((ROOT/n).read_bytes())==h,'source pin '+n)
 new=(HERE/'clock_api.inc').read_bytes();require(sha(new)==AUTHOR,'authored API')
 raw=(source/'runtime/src/psx_cycles.c').read_bytes();require(sha(raw)==PINS['private/visual-cd-wait-native-v1/runtime/src/psx_cycles.c'],'clock input')
 old=(HERE.parent/'visual-skip-cd-wait-v1/clock_api.inc').read_bytes();require(raw.count(old)==1,'original API anchor')
 out=raw.replace(old,new,1);require(out.replace(new,old,1)==raw,'original roundtrip')
 return {'runtime/src/psx_cycles.c':out}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.absolute()
 require(ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output');require(src!=out and src not in out.parents and out not in src.parents,'separate output')
 data=prepare(src);(out/'runtime/src').mkdir(parents=True)
 for n,b in data.items():(out/n).write_bytes(b)
 (out/'manifest.json').write_text(json.dumps({'schema':'srw-cd-wait-native-v2','source_pins':PINS,'authored_api':AUTHOR,'outputs':{n:sha(b) for n,b in data.items()},'changed_translation_units':list(data),'existing_sampler_disabled_or_newly_enabled':False,'new_logging':False},indent=2)+'\n')
