#!/usr/bin/env python3
"""Compose the frozen palette retiming with the frozen voice-omission adapter."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,sys
H=Path(__file__).resolve().parent;R=H.parents[1];OLD=R/'public/visual-skip-semantic-palette-v1'
PINS={
'private/visual-skip-voice-omit-prepared-v2/runtime/semantic_runtime.cpp':'b6dcb28be9a458e3a88ae780c871b78d28a41c59ccfb4328b3637f126b3b2d79',
'private/visual-skip-semantic-voice-prepared-v1/runtime/expected_asset_data.hpp':'c76cbaa30b533067001111b1675a1de6d1968d8d08bd677bb8ca0ab56bdf0615',
'public/visual-skip-semantic-palette-v1/prepare_runtime.py':'bb2e4a7c4eec4ae6d9c04be137cf3f00ba021e59ce0a79f866c0f631bf7a49a7',
'public/visual-skip-semantic-palette-v1/palette.py':'dae81a09634e76cc95ea1c4c03ac1c94de38109b27c22952ed7ce0dab32dad0b',
'public/visual-skip-voice-omit-v1/publication-manifest.json':'d1b0c605b66cdd26762d075aae7d6182354e3d9213a1216661991a16f6817ec3'}
NOTICE_OLD='}else event("installed");'
NOTICE_NEW='}else {event("installed");palette4_installed_notice();} /* SRW_PALETTE4_NOTICE */'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def insert(s,a,b):
 req(s.count(a)==1,'single insertion anchor');return s.replace(a,a+'\n/* SRW_PALETTE4_BEGIN */\n'+b+'\n/* SRW_PALETTE4_END */\n')
def inverse(s):
 s=s.replace('selected_first()','a::kReplacementMain154').replace('selected_second()','a::kReplacementMain57').replace(NOTICE_NEW,NOTICE_OLD)
 return re.sub(r'\n/\* SRW_PALETTE4_BEGIN \*/\n.*?\n/\* SRW_PALETTE4_END \*/\n','',s,flags=re.S)
def load_transform():
 sys.path.insert(0,str(OLD));spec=importlib.util.spec_from_file_location('palette4_previous_transform',OLD/'prepare_runtime.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.absolute()
 req(out==out.resolve() and R/'private' in out.parents and not out.exists(),'fresh private source output')
 for n,h in PINS.items():req(sha(R/n)==h,'input identity '+n)
 m=load_transform();header=(R/list(PINS)[1]).read_text();changed,proof=m.transform(header)
 first=m.array(changed,'ReplacementMain154')[1];second=m.array(changed,'ReplacementMain57')[1]
 private_header='#pragma once\n#include <array>\n#include <cstdint>\nnamespace srw::semantic_skip::palette4 {\n'+m.formatted('First',first)+m.formatted('Second',second)+'}\n'
 old=(R/list(PINS)[0]).read_text();s=old
 for name,call in [('a::kReplacementMain154','selected_first()'),('a::kReplacementMain57','selected_second()')]:
  req(s.count(name)==2,'exact install and held uses');s=s.replace(name,call)
 s=insert(s,'#include "expected_asset_data.hpp"','#include "palette_choice_private.hpp"')
 s=insert(s,'namespace a=srw::semantic_skip::assets;',(H/'palette_choice.inc').read_text())
 req(s.count(NOTICE_OLD)==1,'single successful installation');s=s.replace(NOTICE_OLD,NOTICE_NEW)
 req(inverse(s)==old,'exact voice adapter inverse')
 protected={str(R/n):h for n,h in PINS.items()}
 for p in [H/'palette_choice.inc',Path(__file__),m.TAPE,m.REVIEW,R/'public/visual-skip-semantic-residual-v1/intro-barrier-review.md']:
  protected[str(p)]=sha(p)
 outputs={'runtime/semantic_runtime.cpp':s,'runtime/palette_choice_private.hpp':private_header}
 out.mkdir();(out/'runtime').mkdir()
 for n,v in outputs.items():(out/n).write_text(v)
 manifest={'schema':'srw-voice-palette-source-v1','protected_inputs':protected,'outputs':{n:sha(out/n) for n in outputs},'original_adapter_exact_inverse':True,'compiled_consumers':['semantic_runtime.cpp'],'existing_headers_unchanged':True,'original_asset_arrays_unchanged':True,'original_backup_restored':True,'replacement_delta_bytes':4,'proof':proof,'native_producer_seam_unchanged':True,'new_guest_logging':False}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'outputs':list(outputs),'replacement_delta_bytes':4,'adapter_inverse':True}),flush=True)
if __name__=='__main__':main()
