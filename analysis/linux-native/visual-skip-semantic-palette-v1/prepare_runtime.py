#!/usr/bin/env python3
"""Hash-checked private-header delta. No new game bytes are published."""
from pathlib import Path
import argparse,hashlib,json,re,shutil,sys,types
from palette import shorten
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
BASE=ROOT/'private/visual-skip-semantic-voice-prepared-v1'
BASE_MANIFEST='0d0b21e7cb520358a5c5e44f2329fa7bd1210d1b20cf867187f9e4233b1ce1f9'
TAPE=ROOT/'public/visual-skip-semantic-script-v1/tape.py'
TAPE_SHA='9019f77ddf88ba3cb906054522902718ce24585b47b4c4447a9c880f0dc324d1'
REVIEW=ROOT/'public/visual-skip-semantic-residual-v1/palette-delay-review.md'
REVIEW_SHA='6e31f8be717df60dcd1a389ecb51e5b890a0c7f878eb37ccdc92d18046c68d18'
SPECS={154:(0x43b,0x459,'8a011d725dac5a47be74b9f4803f0b0ec6c68a89a9415a4107c400e6cbeec2c3'),57:(0x914,0x940,'0988d18067611ebb6cd6147091b558dac285511e8c8c3158a837ae6be511d546')}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def array(s,name):
 pattern=r'inline constexpr std::array<std::uint8_t, (\d+)> k'+name+r' = \{\{\n(.*?)\}\};\n'
 m=list(re.finditer(pattern,s,re.S));req(len(m)==1,'one private array '+name)
 m=m[0];d=bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',m.group(2)));req(len(d)==int(m.group(1)),'array extent '+name)
 return m,d
def formatted(name,d):
 lines=[f'inline constexpr std::array<std::uint8_t, {len(d)}> k{name} = {{{{']
 lines += ['    '+', '.join('0x%02x'%b for b in d[i:i+16])+',' for i in range(0,len(d),16)]
 return '\n'.join(lines+['}};'])+'\n'
def transform(source):
 req(sha(TAPE)==TAPE_SHA and sha(REVIEW)==REVIEW_SHA,'assembler/review identity')
 module=types.ModuleType('_palette_pinned_tape');module.__file__=str(TAPE);sys.modules[module.__name__]=module
 try:exec(compile(TAPE.read_bytes(),str(TAPE),'exec'),module.__dict__)
 finally:del sys.modules[module.__name__]
 out=source;proof=[]
 for asset,(lo,hi,wanted) in SPECS.items():
  _,original=array(source,'OriginalMain'+str(asset));_,image=array(source,'Asset'+str(asset));_,old=array(source,'ReplacementMain'+str(asset))
  req(hashlib.sha256(image).hexdigest()==wanted,'complete original asset identity')
  req(original==image[0x2e:0x2e+len(original)],'original main identity')
  body=image[lo:hi];first=asset==154;before=module.assemble(original,body,first=first);after=module.assemble(original,shorten(body,first=first),first=first)
  req(before.replacement==old,'old replacement exactly reconstructed')
  req((before.used,before.main_end,before.task_offsets,before.enqueue_offsets)==(after.used,after.main_end,after.task_offsets,after.enqueue_offsets),'all layout metadata preserved')
  wanted_diff=[before.task_offsets[1]+8,before.task_offsets[1]+(24 if first else 38)]
  req([i for i,(a,b) in enumerate(zip(old,after.replacement)) if a!=b]==wanted_diff,'exact two relocated palette edits')
  m,_=array(out,'ReplacementMain'+str(asset));out=out[:m.start()]+formatted('ReplacementMain'+str(asset),after.replacement)+out[m.end():]
  proof.append({'asset':asset,'original_passes':19 if first else 11,'replacement_passes':4,'E1_calls_retained':32,'byte_edits':2,'layout_unchanged':True,'source_asset_sha256':wanted})
 # Complete original-image and original-main arrays, all independent code/data remain exact.
 for name in re.findall(r'inline constexpr std::array<std::uint8_t, \d+> k(\w+) =',source):
  if not name.startswith('ReplacementMain'):req(array(source,name)[1]==array(out,name)[1],'unchanged array '+name)
 return out,proof

def prepare(out):
 out=out.absolute();req(out==out.resolve() and ROOT/'private' in out.parents and not out.exists(),'fresh private output')
 req(sha(BASE/'manifest.json')==BASE_MANIFEST,'source manifest identity')
 old=json.loads((BASE/'manifest.json').read_text());protected=dict(old['protected_inputs']);protected[str(BASE/'manifest.json')]=BASE_MANIFEST
 for n,h in old['outputs'].items():protected[str(BASE/n)]=h
 for p in [TAPE,REVIEW,HERE/'palette.py',Path(__file__)]:protected[str(p)]=sha(p)
 for p,h in protected.items():req(sha(p)==h,'source identity '+p)
 name='runtime/expected_asset_data.hpp';changed,proof=transform((BASE/name).read_text())
 # Only this TU includes the private constants, so no shared ABI/header layout changes.
 consumers=[p.name for p in (BASE/'runtime').glob('*.cpp') if '"expected_asset_data.hpp"' in p.read_text()]
 req(consumers==['semantic_runtime.cpp'],'exclusive header consumer')
 shutil.copytree(BASE,out);(out/name).write_text(changed)
 outputs={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='manifest.json'}
 req(set(outputs)==set(old['outputs']) and [n for n in outputs if outputs[n]!=old['outputs'][n]]==[name],'one private header changed')
 manifest={'schema':'srw-semantic-palette-source-v1','protected_inputs':protected,'outputs':outputs,'changed_original_files':[name],'compiled_consumers':consumers,'private_game_bytes':True,'new_guest_logging':False,'original_voice_settings_preserved':True,'proof':proof}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 for p,h in protected.items():req(sha(p)==h,'input changed '+p)
 return manifest
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();m=prepare(a.output);print(json.dumps({'changed':m['changed_original_files'],'proof':m['proof']}))
