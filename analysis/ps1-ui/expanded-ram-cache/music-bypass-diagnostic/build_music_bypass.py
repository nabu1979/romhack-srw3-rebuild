"""Diagnostic only: remove every music hook from exact v3, keep core bytes intact."""
from pathlib import Path
import argparse,hashlib,json,struct,zlib
EXPECTED='a5c20284c3ecb68c14ee3f6392732df5bc8d7a577e9501710b80a71f5b77a7fd'
REMOVE={0x8005730c,0x80055734,0x8005583c,0x800557cc,0x8005534c,0x80055ff0,0x80055cd0,0x8011d038,0x8005a8f8,0x8005a8fc}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def build(source,boot,out):
 need(not out.exists() and 'private' in out.resolve().parts,'fresh private output')
 core=(source/'core.bin').read_bytes();manifest=json.loads((source/'loader-input.json').read_text());oldmanifest=(source/'loader-input.json').read_bytes();raw=boot.read_bytes()
 need(len(core)==65536 and sha(core)==EXPECTED==manifest['resident_sha256'],'exact v3 core')
 need(zlib.crc32(core)&0xffffffff==manifest['resident_crc32'],'core CRC')
 need(sha(raw)==manifest['base_boot_sha256']=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319','approved original UI')
 original_init=manifest['init_entry'];patches=manifest['patches'];need(len(patches)==37 and len({p[0] for p in patches})==37,'v3 patch list')
 removed=[p for p in patches if p[0] in REMOVE];kept=[p for p in patches if p[0] not in REMOVE]
 need(len(removed)==10 and {p[0] for p in removed}==REMOVE and len(kept)==27,'exact music removal set')
 for pc,old,new in patches:need(struct.unpack_from('<I',raw,pc-0x80010000+2048)[0]==old,'original preimage')
 # No remaining call/jump or callback pointer reaches the music bridge.
 for _,_,w in kept:
  target=(0x80000000|((w&0x3ffffff)<<2)) if w>>26 in (2,3) else w
  need(not 0x8020b000<=target<0x8020be1c,'remaining music target')
 manifest['patches']=kept;manifest['music_scope']='disabled: all ten music patch words absent; original instructions remain'
 need(manifest['init_entry']==original_init,'init identity');manifest['diagnostic_only']=True;manifest['music_hooks_enabled']=False
 report=dict(schema='resident-v3-music-bypass-diagnostic',core_sha256=sha(core),core_bytes=len(core),original_patch_count=37,remaining_patch_count=27,music_patch_words_removed=10,core_identical=True,init_entry_identical=True,remaining_patch_words_identical=True,original_UI_music_instructions_preserved=True,unused_music_state_zero_init_retained=True,game_executed=False,symptom_resolution_unverified=True,source_recipe_sha256=sha(Path(__file__).read_bytes()))
 need((source/'core.bin').read_bytes()==core and (source/'loader-input.json').read_bytes()==oldmanifest and boot.read_bytes()==raw,'source preservation')
 out.mkdir(parents=True)
 for name,data in [('core.bin',core),('loader-input.json',(json.dumps(manifest,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  (out/name).write_bytes(data);need((out/name).read_bytes()==data,'readback')
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--boot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);n=p.parse_args();print(json.dumps(build(n.source,n.boot,n.out),indent=2))
