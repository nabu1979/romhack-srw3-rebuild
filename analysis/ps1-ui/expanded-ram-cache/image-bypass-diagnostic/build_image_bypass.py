"""Exact image-only diagnostic manifest; private core bytes are unchanged."""
from pathlib import Path
import argparse,hashlib,json,struct,zlib
EXPECTED='6ee961670fe72d86e027fb097b7c94c6b95754f056e7aad360c6cc678710a15e'
BOOT='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
REMOVE={0x80099064,0x800990d8,0x80099084,0x8009910c,0x8006f5a4,0x8006f5f0,0x8006ed24,0x8006ee88,0x8006eec4}
ALLOC={0x80058680,0x80058bdc,0x80058e18,0x80058f4c,0x800591a0}
MUSIC={0x8005730c,0x80055a04,0x8005a8f8,0x8005a8fc}
OLD_MUSIC={0x80055734,0x8005583c,0x800557cc,0x8005534c,0x80055ff0,0x80055cd0,0x8011d038}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,why):
 if not ok:raise ValueError(why)
def build(source,boot,out):
 need(not out.exists() and 'private' in out.resolve().parts,'fresh private output')
 core=(source/'core.bin').read_bytes();mb=(source/'loader-input.json').read_bytes();manifest=json.loads(mb);raw=boot.read_bytes()
 need(len(core)==65536 and sha(core)==EXPECTED==manifest['resident_sha256'],'exact latest chunk core')
 need(zlib.crc32(core)&0xffffffff==manifest['resident_crc32'],'core CRC')
 need(sha(raw)==BOOT==manifest['base_boot_sha256'],'original BOOT')
 patches=manifest['patches'];pcs={p[0] for p in patches}
 need(len(patches)==31 and len(pcs)==31 and REMOVE|ALLOC|MUSIC<=pcs and not OLD_MUSIC&pcs,'baseline patch scope')
 for pc,old,new in patches:need(struct.unpack_from('<I',raw,pc-0x80010000+2048)[0]==old,'original preimage')
 removed=[p for p in patches if p[0] in REMOVE];kept=[p for p in patches if p[0] not in REMOVE]
 need(len(removed)==9 and len(kept)==22,'exact nine image patch words removed')
 need([p for p in kept if p[0] in ALLOC|MUSIC]==[p for p in patches if p[0] in ALLOC|MUSIC],'allocator/music unchanged')
 original_init=manifest['init_entry'];manifest['patches']=kept
 manifest['diagnostic_only']=True;manifest['image_hooks_enabled']=False;manifest['image_resident_scope']='disabled: robot/face four load/draw and five normalizer calls restored to original'
 manifest['music_scope']='unchanged music-only two read callers and successful completion capture; original SDK/copy/open/close/poll'
 need(manifest['init_entry']==original_init,'init unchanged')
 report=dict(schema='chunk-v1-image-bypass-diagnostic',core_sha256=sha(core),core_bytes=len(core),original_patch_count=31,remaining_patch_count=22,image_patch_words_removed=9,core_identical=True,init_entry_identical=True,remaining_patch_words_identical=True,allocator_five_observers_preserved=True,music_four_patch_words_preserved=True,old_music_direct_SDK_hooks_absent=True,unused_image_code_and_metadata_init_retained=True,original_image_instructions_preserved=True,game_executed=False,symptom_resolution_unverified=True,media_built=False,source_recipe_sha256=sha(Path(__file__).read_bytes()))
 need((source/'core.bin').read_bytes()==core and (source/'loader-input.json').read_bytes()==mb and boot.read_bytes()==raw,'source preservation')
 out.mkdir(parents=True)
 for name,data in [('core.bin',core),('loader-input.json',(json.dumps(manifest,indent=2)+'\n').encode()),('BUILD.json',(json.dumps(report,indent=2)+'\n').encode())]:
  (out/name).write_bytes(data);need((out/name).read_bytes()==data,'output readback')
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--boot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);n=p.parse_args();print(json.dumps(build(n.source,n.boot,n.out),indent=2))
