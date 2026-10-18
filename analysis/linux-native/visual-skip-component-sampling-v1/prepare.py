#!/usr/bin/env python3
"""Source-pinned, exactly reversible host-only function sampling inserts."""
from pathlib import Path
import argparse, hashlib, json, re
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
BASE_BINARY='a3cda537b7ccd06b977bc9c5b2e991426185c80befdefd271d464f470658330f'
SOURCES={
 'main.cpp':('private/psxrecomp-visual-wait-v2/runtime/src/main.cpp','f6b255e9542074814fc6d070ecb82145a1346692db0fb86671c34163304e1213'),
 'memory.c':('private/psxrecomp-visual-wait-v2/runtime/src/memory.c','e55ae9f7611c9b104121052fda61ba0f0732d0b92f1583ca59ba97e72e6b9177'),
 'gpu_sw_renderer.c':('psxrecomp/runtime/src/gpu_sw_renderer.c','4369568f724850fdac08496f0b53c88db01d083955c02bf15bfd1cb7871c1ec8'),
 'dirty_ram_interp.c':('psxrecomp/runtime/src/dirty_ram_interp.c','d3a10aa5e24106f2c3d6e28dc48e1c3d213492f5e653d68b9deff220f5fdcf5a'),
 'psx_cycles.c':('private/visual-cd-wait-native-v2/runtime/src/psx_cycles.c','cb4e4fcaed34d8868e3013708d038b7c6b3808e44c684f922b8f43450f0ee33c'),
}
HOST='private/psxrecomp-visual-wait-v2/runtime/src/srw_visual_skip_runtime_host.inc'
HOST_SHA='7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a'
DRAW_NAMES=['flat_triangle','gouraud_triangle','textured_triangle','shaded_textured_triangle','flat_rect','textured_rect','textured_rect_scaled','line','shaded_line']
AUTHORED=['srw_component_sampling.h','sampling_core.hpp','sampling_core.cpp','component_sampling.cpp']
AUTHOR_PINS={'srw_component_sampling.h': '3519a634a3acb22356db7e2fb73fc7436514e7a628d749ae09adb3a022306b04', 'sampling_core.hpp': '52b460b70246c9870aa5f960c95edf081f59486c0d8be28569d722824771338c', 'sampling_core.cpp': 'a2d5562e9e6eb592ab041c267cd37314356dc2a3b17c2361db40a002a99a9381', 'component_sampling.cpp': '746ad6539bbc591e50b4f52792e1b543866f450f5dd8adcf9a54e17c5490ff62'}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def masked(text):
 # Keep offsets while excluding braces/return words in comments and literals.
 p=re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',re.S)
 return p.sub(lambda m:''.join('\n' if c=='\n' else ' ' for c in m.group()),text)
def body_span(text,name):
 m=masked(text);pat=re.compile(r'^(?:int|void)\s+'+re.escape(name)+r'\s*\([^;{]*\)\s*\{',re.M)
 matches=list(pat.finditer(m));require(len(matches)==1,'one body '+name)
 start=matches[0].end()-1;depth=1;end=start+1
 while end<len(m) and depth:
  if m[end]=='{':depth+=1
  elif m[end]=='}':depth-=1
  end+=1
 require(depth==0,'balanced body '+name)
 return start+1,end-1

def instrument(text,name,category,is_void,expected_returns):
 start,end=body_span(text,name);body=text[start:end];m=masked(body)
 returns=list(re.finditer(r'\breturn\b([^;]*);',m));require(len(returns)==expected_returns,'return count '+name)
 edits=[]
 for match in returns:
  old=body[match.start():match.end()];expr=body[match.start()+len('return'):match.end()-1].strip()
  if is_void:
   require(not expr,'void return '+name)
   new='{ if (srw_component_ticket) srw_component_sample_leave(srw_component_ticket); '+old+' }'
  else:
   require(expr in ('0','1','r'),'pinned integer return '+name)
   new='{ const int srw_component_result = ('+expr+'); if (srw_component_ticket) srw_component_sample_leave(srw_component_ticket); return srw_component_result; }'
  edits.append((match.start(),match.end(),old,new))
 out=body
 for a,b,old,new in reversed(edits):out=out[:a]+new+out[b:]
 entry='\n    const uint64_t srw_component_ticket = srw_component_sample_enter('+category+');\n'
 tail='\n    if (srw_component_ticket) srw_component_sample_leave(srw_component_ticket);\n' if is_void else ''
 newbody=entry+out+tail
 # Reverse local inserts; masks and source-wide pins prohibit ambiguous changes.
 reverse=newbody[len(entry):len(newbody)-len(tail) if tail else len(newbody)]
 for _,_,old,new in edits:
  require(new in reverse,'reverse return '+name);reverse=reverse.replace(new,old,1)
 require(reverse==body,'exact body reversal '+name)
 return text[:start]+newbody+text[end:]

def patch_sources(raw):
 outputs={};stats={}
 for name,(path,pin) in SOURCES.items():
  data=raw[path];require(sha(data)==pin,'source pin '+name);s=data.decode();original=s
  if name=='gpu_sw_renderer.c':
   counts=[0,0,1,1,0,0,1,0,0]
   # Counts checked against the exact source, never inferred during patching.
   for suffix,count in zip(DRAW_NAMES,counts):s=instrument(s,'sw_draw_'+suffix,'SRW_COMPONENT_SW_DRAW',True,count)
  elif name=='dirty_ram_interp.c':s=instrument(s,'dirty_ram_dispatch','SRW_COMPONENT_FALLBACK_ROUTE',False,1)
  elif name=='psx_cycles.c':s=instrument(s,'psx_devices_mmio_sync','SRW_COMPONENT_MMIO_SYNC',True,1)
  elif name=='memory.c':s=instrument(s,'dirty_ram_text_native_ok_ranges_from','SRW_COMPONENT_STATIC_VALIDATION',False,6)
  s='#include "srw_component_sampling.h"\n'+s
  outputs['runtime/src/'+name]=s.encode();stats[name]={'source_sha256':pin,'output_sha256':sha(s.encode())}
 data=raw[HOST];require(sha(data)==HOST_SHA,'host include pin');s=data.decode()
 old='static void srw_visual_skip_record(SrwVisualTransition transition) {\n'
 new=old+'    if (transition == SrwVisualTransition::begin) srw_component_sample_begin();\n    else srw_component_sample_finish(transition == SrwVisualTransition::normal_end ? 1 : 0);\n'
 require(s.count(old)==1,'lifecycle anchor');out=s.replace(old,new);require(out.replace(new,old)==s,'lifecycle reversal')
 outputs['runtime/src/srw_visual_skip_runtime_host.inc']=out.encode()
 return outputs,stats

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 require(ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output required')
 raw={p:(ROOT/p).read_bytes() for p,_ in SOURCES.values()};raw[HOST]=(ROOT/HOST).read_bytes()
 outputs,stats=patch_sources(raw)
 require(set(AUTHOR_PINS)==set(AUTHORED),'authored pin set')
 for name in AUTHORED:
  data=(HERE/name).read_bytes();require(sha(data)==AUTHOR_PINS[name],'authored pin '+name)
  location='runtime/include/' if name.endswith(('.h','.hpp')) else 'runtime/src/'
  outputs[location+name]=data
 for name,data in outputs.items():
  p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 manifest={'schema':'srw-component-sampling-prepared-v1','base_binary_sha256':BASE_BINARY,'sources':stats,'host_include_sha256':HOST_SHA,'outputs':{n:sha(b) for n,b in outputs.items()},'changed_existing_translation_units':list(SOURCES),'added_translation_units':['component_sampling.cpp'],'core_compiled_inside_adapter':True,'existing_shared_headers_changed':False,'new_guest_logging':False}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'output':str(out),'files':len(outputs)}),flush=True)
if __name__=='__main__':main()
