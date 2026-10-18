#!/usr/bin/env python3
"""Compose two frozen additive recipes in memory; optionally emit a new private delta."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, re, sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
EXPECTED_COMBINED='7c8283ffc142067d5f9e58d0331babf6aec4d406bce3bb38c840942486dae982'
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def check_pins():
 pins=json.loads((HERE/'dependency-pins.json').read_text())
 for n,h in pins.items():require(sha((ROOT/n).read_bytes())==h,'dependency mismatch '+n)
 return pins
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def position(o,text,anchor,owner=None,after=False):
 body=o.function(text,owner) if owner else text
 return (text.index(body) if owner else 0)+o.unique(body,anchor,'composition anchor')+(len(anchor) if after else 0)
def compose(o,v,original136,original137,owned,visual137):
 additions={136:[],137:[]}
 for shard,text in [(136,original136),(137,original137)]:
  hooks=('admit','evasion') if shard==136 else ('barrier','publish','commit_enter','commit_finish')
  additions[shard].append((position(o,text,o.INCLUDE,after=True),'owned-declarations',o.declarations(hooks)))
  if shard==136:
   additions[shard]+=[(position(o,text,o.slice_anchor('8009426C',33),after=True),'owned-admit',o.ADMIT),
    (position(o,text,o.cps_anchor('80097F44'),'func_8009426C'),'owned-evasion',o.bypass('evasion','80094624'))]
  else:
   additions[shard]+=[(position(o,text,o.cps_anchor('80097CEC'),'func_80094C70'),'owned-barrier',o.bypass('barrier','80094D40')),
    (position(o,text,o.slice_anchor('80095194',12),after=True),'owned-publish',o.PUBLISH),
    (position(o,text,o.slice_anchor('800957A8',28),'func_800957A8',True),'owned-commit-enter',o.COMMIT_ENTER),
    (position(o,text,o.COMMIT_RETURN,'func_800957A8'),'owned-commit-finish',o.COMMIT_FINISH)]
  recreated=text
  for p,tag,code in sorted(additions[shard],reverse=True):recreated=recreated[:p]+code+recreated[p:]
  require(recreated==owned[shard-136],'owned recipe reconstruction mismatch')
 spans=[]
 for match in re.finditer(r'/\* SRW_VISUAL_INSERT_BEGIN ([^\n]+) \*/\n.*?/\* SRW_VISUAL_INSERT_END \1 \*/\n',visual137,re.S):
  prefix=v.strip_insertions(visual137[:match.start()]);require(original137.startswith(prefix),'visual coordinate mismatch')
  spans.append((len(prefix),match.group(1),match.group(0)))
 require(len(spans)==3,'unexpected visual137 insertions')
 positions={}
 for p,tag,code in additions[137]:positions.setdefault(p,[]).append(('owned',tag,code))
 for p,tag,code in spans:positions.setdefault(p,[]).append(('visual',tag,code))
 combined=original137;collisions=[]
 for p,items in sorted(positions.items(),reverse=True):
  items.sort(key=lambda x:0 if x[0]=='owned' else 1)
  combined=combined[:p]+''.join(x[2] for x in items)+combined[p:]
  if len(items)>1:collisions.append({'offset':p,'order':[x[1] for x in items]})
 require(len(collisions)==3,'unexpected coincident insertion')
 require(v.strip_insertions(combined)==owned[1],'visual removal does not restore owned')
 restored=combined
 for _,_,code in additions[137]:
  require(restored.count(code)==1,'owned span ambiguity');restored=restored.replace(code,'',1)
 require(restored==visual137,'owned removal does not restore visual')
 require(o.stores(original137)==o.stores(combined),'original stores changed')
 require(sha(combined.encode())==EXPECTED_COMBINED,'unapproved combined source')
 return combined,sorted(collisions,key=lambda x:x['offset'])
def prepare(generated,boot):
 pins=check_pins()
 o=load('combined_owned',HERE.parent/'sfc-owned-trial/prepare_owned_source.py')
 v=load('combined_visual',HERE.parent/'visual-skip-game-admission-v3/prepare_game_admission.py')
 report,owned=o.verify(boot,generated/o.OUTPUT_SHARDS[0],generated/o.OUTPUT_SHARDS[1],generated/'SLPS_025.30_dispatch.c')
 visual,vm=v.prepare(generated,boot)
 original=[(generated/n).read_text() for n in o.OUTPUT_SHARDS]
 combined,order=compose(o,v.v6,*original,owned,visual[o.OUTPUT_SHARDS[1]].decode())
 out={o.OUTPUT_SHARDS[0]:owned[0].encode(),o.OUTPUT_SHARDS[1]:combined.encode()}
 meta={'schema':'srw-owned-visual-combined-v1','profile':o.PROFILE,'result_domain':{'primary':3,'secondary':[0,2,6]},
  'dependency_pins':pins,'original_pins':{'BOOT':o.BOOT_SHA,'dispatch':o.DISPATCH_SHA,'136':o.SHARD136_SHA,'137':o.SHARD137_SHA},
  'components':list(o.SOURCES),'component_include_dirs':list(o.INCLUDES),'shared_order':order,
  'both_recipes_exactly_restored':True,'original_store_lines_preserved':True,
  'visual_shards_other_than137':{n:sha(data) for n,data in visual.items() if n.endswith('.c') and n!=o.OUTPUT_SHARDS[1]},
  'visual_authored_outputs':{n:sha(data) for n,data in visual.items() if not n.endswith('.c')},
  'outputs':{n:sha(data) for n,data in out.items()},'save_rewind_blockers_unchanged':True,'runtime_changes':False,'guest_execution':False}
 return out,meta
def materialize(generated,boot,output,private_root):
 generated=generated.resolve();boot=boot.resolve();output=output.absolute();private_root=private_root.resolve()
 require(not output.exists() and not output.is_symlink(),'absent output required')
 resolved=output.resolve();require(private_root in resolved.parents,'private output required')
 require(output==resolved,'symlink output path rejected')
 for source in [generated,boot.parent,HERE]:require(source!=resolved and source not in resolved.parents and resolved not in source.parents,'input/output overlap')
 out,meta=prepare(generated,boot);output.mkdir(parents=True)
 for n,data in out.items():
  with (output/n).open('xb') as f:f.write(data)
 (output/'combined-manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
 check_pins()
 return meta
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['generated','boot']:ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--output',type=Path);ap.add_argument('--private-root',type=Path);a=ap.parse_args()
 if a.output:
  require(a.private_root is not None,'private-root required');m=materialize(a.generated,a.boot,a.output,a.private_root)
 else:_,m=prepare(a.generated,a.boot)
 print(json.dumps(m,indent=2))
if __name__=='__main__':main()
