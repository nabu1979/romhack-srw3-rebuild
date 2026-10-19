#!/usr/bin/env python3
# Private authored source-identity checks; no new license grant.
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def need(ok,why):
 if not ok:raise ValueError(why)
def verify():
 pins=json.loads((HERE/'source-pins.json').read_text())
 for name,digest in pins['files'].items():need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,'pinned input changed '+name)
 boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 for row in pins['instruction_spans']:
  begin=int(row['begin'],16);end=int(row['end_exclusive'],16);need(begin%4==end%4==0 and begin<end,'whole instructions');need(hashlib.sha256(boot[begin-0x8000f800:end-0x8000f800]).hexdigest()==row['sha256'],'instruction span')
 manifest=ROOT/'public/sfc-normal-move-lease/artifact-manifest.json'
 for name,digest in json.loads(manifest.read_text())['files'].items():need(hashlib.sha256((manifest.parent/name).read_bytes()).hexdigest()==digest,'frozen Lease')
 return {'schema':'move-postmark-source-verification-v1','files':len(pins['files']),'instruction_spans':len(pins['instruction_spans']),'game_execution':False,'save_input':False,'source_bytes_exported':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
