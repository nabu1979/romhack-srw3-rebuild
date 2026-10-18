#!/usr/bin/env python3
"""Fold only already-unarmed CD observer resets; original IRQ work is unchanged."""
from pathlib import Path
import argparse,hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
SOURCE='private/visual-cd-wait-native-v1/runtime/src/cd_wait_runtime.cpp'
OLD=' if(!active)return;\n if(busy||!safe){reset();return;}\n if(!sequence_armed)return;'
NEW=' // Unarmed implies reset Planner, sequence0 and null owner (all writers pinned).\n if(!active||!sequence_armed)return;\n if(busy||!safe){reset();return;}'
def sha(b):return hashlib.sha256(b).hexdigest()
PIN='6520ff50016d3c0ae42fddbc4af13335238fbdc62293f39b6405511cf1a134b2'
def require(x,m):
 if not x:raise ValueError(m)
def prepare(raw):
 require(sha(raw)==PIN,'adapter identity');s=raw.decode();require(s.count(OLD)==1,'note anchor')
 # Fail closed if the invariant ownership changes in a future source.
 require(s.count('sequence_armed=false')==2,'false writer count')
 require(s.count('sequence_armed=true')==1,'true writer count')
 require(s.count('planner.observe(')==1 and s.count('planner.reset()')==1,'Planner owners')
 require('void reset(){planner.reset();sequence_armed=false;sequence=0;owner=nullptr;}' in s,'common reset')
 require('const auto p=planner.observe(o);owner=c;sequence=0;sequence_armed=true;' in s,'atomic arm')
 out=s.replace(OLD,NEW);require(out.replace(NEW,OLD)==s,'exact reversal')
 return out.encode()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.absolute()
 require(ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output')
 raw=(ROOT/SOURCE).read_bytes();new=prepare(raw);path=out/'runtime/src/cd_wait_runtime.cpp';path.parent.mkdir(parents=True);path.write_bytes(new)
 (out/'manifest.json').write_text(json.dumps({'schema':'srw-cd-wait-native-v3','source':SOURCE,'source_sha256':PIN,'outputs':{'runtime/src/cd_wait_runtime.cpp':sha(new)},'changed_translation_units':['cd_wait_runtime.cpp'],'shared_header_changes':False,'guest_or_device_changes':False},indent=2)+'\n')
