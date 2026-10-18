#!/usr/bin/env python3
"""Change only four host-only sampling gap constants; all execution hooks stay v1."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OLD=HERE.parent/'visual-skip-component-sampling-v1'
V1='95a2752e4e10299457d103b7fbf23c5b7fafa32d5ea3cd3717c0b66c5b3df0e5'
HEADER='52b460b70246c9870aa5f960c95edf081f59486c0d8be28569d722824771338c'
BEFORE='constexpr std::uint64_t kMeanGaps[kCategoryCount] = {64, 1024, 4096, 4096};'
AFTER='constexpr std::uint64_t kMeanGaps[kCategoryCount] = {256, 4096, 4096, 16384};'
FILES=['srw_component_sampling.h','sampling_core.hpp','sampling_core.cpp','component_sampling.cpp']
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,m):
 if not x:raise ValueError(m)
def verify_v1():
 require(sha((OLD/'validation.json').read_bytes())==V1,'frozen v1 manifest')
 v=json.loads((OLD/'validation.json').read_text())
 for n,h in v['authored_hashes'].items():require(sha((OLD/n).read_bytes())==h,'frozen v1 file '+n)
 return v

def patch(raw):
 require(sha(raw)==HEADER,'core header pin');s=raw.decode();require(s.count(BEFORE)==1,'gap anchor')
 new=s.replace(BEFORE,AFTER);require(new.replace(AFTER,BEFORE)==s,'exact reversal')
 return new.encode()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 require(ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output')
 v=verify_v1();outputs={}
 for name in FILES:
  raw=(OLD/name).read_bytes();data=patch(raw) if name=='sampling_core.hpp' else raw
  loc=('runtime/include/' if name.endswith(('.h','.hpp')) else 'runtime/src/')+name;p=out/loc;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);outputs[loc]=sha(data)
 m={'schema':'srw-component-sampling-prepared-v2','base_v1_validation_sha256':V1,'outputs':outputs,'only_semantic_change':'host mean gaps 256/4096/4096/16384','original_header_sha256':HEADER,'hard_clock_cap':32770,'new_guest_logging':False,'changed_translation_units':['component_sampling.cpp'],'existing_instrumented_objects_reused':5}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps({'output':str(out),'files':len(outputs)}),flush=True)
if __name__=='__main__':main()
