#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fixed single-candidate frame relocation and fresh private raw-disc copy.

Only the existing UI pool, 70 self-relative table words, and four font address
words may change. No executable/asset/patch bytes are embedded in this source.
"""
import argparse,hashlib,importlib.util,json,os,shutil,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; PRIVATE=HERE.parent/'private'
DELTA=0x8000f800
RECIPE_SHA='42037e421e42f99cc07618cafab71dbea6297440516e4070a87ae758ce149a69'
def need(v,s):
 if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def load(p,name,expected=None):
 if expected:need(digest(p)==expected,'Source identity '+name)
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def fresh(p):
 p=Path(os.path.abspath(p));need(p.resolve()==p and PRIVATE in p.parents,'Private unaliased output required');need(not os.path.lexists(p),'Fresh output required');return p
def read_at(b,a,n):
 o=a-DELTA;need(0<=o<=len(b)-n,'Address range');return b[o:o+n]
def word(b,a):return struct.unpack('<I',read_at(b,a,4))[0]
def field(v):return int(v,0)
def check_owned(old,new,allowed):
 need(len(old)==len(new),'Output length changed')
 changed=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
 need(all(any(lo<=i<hi for lo,hi in allowed) for i in changed),'Unowned EXE byte changed')
 return len(changed)

def apply_recipe(old,pool,r):
 need(len(old)==1230848 and sha(old)==r['input_identities'][0]['sha256'],'Original EXE identity')
 p=r['pool_replacement'];lo,hi=field(p['start']),field(p['end_exclusive'])
 need((lo,hi)==(0x8003703c,0x800506ef),'Pool ownership');need(len(pool)==hi-lo==p['bytes'] and sha(pool)==p['candidate_sha256'],'Candidate pool identity')
 need(sha(read_at(old,lo,hi-lo))==p['expected_original_sha256'],'Old pool identity')
 for v in r['owned_source_subranges']:need(sha(read_at(old,field(v['start']),v['bytes']))==v['sha256'],'Subrange identity')
 out=bytearray(old);out[lo-DELTA:hi-DELTA]=pool
 allowed=[(lo-DELTA,hi-DELTA)];changedwords=0
 rows=r['map_table']['all_71_old_new_resolutions'];need(len(rows)==71,'71 map entries')
 for i,v in enumerate(rows):
  a=field(v['entry']);o=field(v['expected_old_word']);n=field(v['new_word'])
  need(v['index']==i and a==0x80036ea8+i*4 and word(old,a)==o,'Table old value/order')
  need(a+o==field(v['old_target']) and a+n==field(v['new_target']),'Relative map resolution')
  if o!=n:struct.pack_into('<I',out,a-DELTA,n);allowed.append((a-DELTA,a-DELTA+4));changedwords+=1
 need(changedwords==70,'Changed table count')
 updates=r['font_code_word_updates'];need([field(v['address']) for v in updates]==[0x80086f94,0x80086f98,0x800a5e20,0x800a5e24],'Font code owners')
 for v in updates:
  a=field(v['address']);need(word(old,a)==field(v['expected_old_word']),'Code old value');struct.pack_into('<I',out,a-DELTA,field(v['new_word']));allowed.append((a-DELTA,a-DELTA+4))
 for a in (0x80086f94,0x800a5e20):
  hiw,low=word(out,a),word(out,a+4);signed=(low&65535)-65536 if low&32768 else low&65535
  need(((hiw&65535)<<16)+signed==0x80038144,'Signed LUI carry')
 need(word(out,0x80038144)==0x80038148,'Font pointer')
 need(read_at(out,0x80038148,90112)==read_at(old,0x80037fa4,90112),'Full rawfont unchanged')
 need(read_at(out,0x800506ac,67)==read_at(old,0x800506ac,67),'Tail preserved')
 need(word(out,0x80037038)==0x8003703c and word(out,0x80036ea4)==0x80036ea8 and read_at(out,0x800506ef,5)==read_at(old,0x800506ef,5),'Independent anchors/padding')
 changed=check_owned(old,out,allowed)
 need(out[:2048]==old[:2048] and len(out)==len(old),'PSX EXE header/size')
 return bytes(out),allowed,changed
def build(label):
 need(label and all(x.isalnum() or x in '-_' for x in label),'Label')
 paths={'third_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','f_exe':ROOT/'private/f-ui-reference/extracted/boot.exe','codec_source':ROOT/'frames/asset-capacity/public/codec.py','independent_review_source':ROOT/'ui-review/title-frames/review_boundaries.py','repack_source':ROOT/'frames/repack-assessment/public/assess_repack.py','reference_scan_source':ROOT/'frames/repack-assessment/public/inspect_references.py','recipe':ROOT/'frames/repack-assessment/public/relocation_recipe.json','pool':ROOT/'frames/repack-assessment/private/candidate-normal/asset_pool_candidate.bin','disc':ROOT/'private/inputs/disc/srw3.bin','cue':ROOT/'private/inputs/disc/srw3.cue','disc_source':ROOT/'opening-telop/native-disc-patch/patch_disc.py','disc_test_source':ROOT/'opening-telop/native-disc-patch/test_patch_disc.py'}
 for p in paths.values():need(p.resolve()==p and p.is_file(),'Regular unaliased input')
 before={k:digest(p) for k,p in paths.items()};need(before['recipe']==RECIPE_SHA,'Recipe identity')
 r=json.loads(paths['recipe'].read_text())
 for x in r['input_identities']:need((paths[x['role']].stat().st_size,before[x['role']])==(x['bytes'],x['sha256']),'Input identity '+x['role'])
 rep=load(paths['repack_source'],'frame_repack',before['repack_source']);codec=load(paths['codec_source'],'frame_codec',before['codec_source']);review=load(paths['independent_review_source'],'frame_review',before['independent_review_source'])
 old=paths['third_exe'].read_bytes();pool=paths['pool'].read_bytes()
 assessment,plan,reconstructed=rep.assess(old,paths['f_exe'].read_bytes(),codec,review.decode_lz)
 need(pool==reconstructed,'Independent deterministic pool reconstruction')
 need(plan['self_relative_pointer_updates']==r['map_table']['all_71_old_new_resolutions'] and plan['font_instruction_updates']==r['font_code_word_updates'],'Recipe matches reconstruction')
 new,allowed,count=apply_recipe(old,pool,r)
 # Decode actual whole-EXE address resolution, not just the prebuilt pool.
 for i,v in enumerate(r['map_table']['all_71_old_new_resolutions']):
  a=field(v['entry']);target=a+word(new,a);need(read_at(new,target,4)==b'sc01','Candidate record format')
  raw,n=review.decode_lz(read_at(new,target+4,min(8192,len(new)-(target+4-DELTA))));expected=review.decode_lz(read_at(old,field(v['old_target'])+4,8192))[0]
  need(sha(raw)==r['decoded_contract']['resource0_decoded_sha256'] if i==0 else raw==expected,'Actual decoded logical map')
 need(word(new,0x80036ee8)+0x80036ee8==word(new,0x80036eec)+0x80036eec,'New alias 16/17')
 need(word(new,0x80036fa4)+0x80036fa4==word(new,0x80036fbc)+0x80036fbc,'Existing alias 63/69')
 disc=load(paths['disc_source'],'patch_disc','250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b')
 dt=load(paths['disc_test_source'],'frame_disc_reference','fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42')
 need(before['disc']==disc.IMAGE_HASH and before['cue']==disc.CUE_HASH,'Disc/CUE identity')
 patches={};start,size,_=disc.TARGETS['SLPS_025.30'];out=fresh(PRIVATE/label)
 with disc.read_regular(paths['disc']) as f:
  entries=disc.iso_entries(f,set());need(disc.payload(f,start,size)==old,'Disc EXE identity')
  for off in range(0,size,disc.DATA):
   end=min(off+disc.DATA,size)
   if new[off:end]==old[off:end]:continue
   lba=start+off//disc.DATA;sector=disc.read_sector(f,lba);disc.validate_sector(sector,lba);b=bytearray(sector);b[24:24+end-off]=new[off:end];b=disc.regenerated(b)
   need(b[:24]==sector[:24] and b[24+end-off:2072]==sector[24+end-off:2072],'Sector header or file padding changed')
   need(b==dt.reference_sector(lba,b[24:2072],b[18]) and sector==dt.reference_sector(lba,sector[24:2072],sector[18]),'Independent EDC/P/Q')
   patches[lba]=b
  out.mkdir()
  with (out/'boot.exe').open('xb') as g:g.write(new)
  with (out/'srw3.cue').open('xb') as g:g.write(paths['cue'].read_bytes())
  with (out/'srw3.bin').open('xb') as g:
   f.seek(0)
   for lba in range(disc.IMAGE_SIZE//disc.RAW):
    b=f.read(disc.RAW);need(len(b)==disc.RAW,'Short source');g.write(patches.get(lba,b))
  with (out/'srw3.bin').open('rb') as g:verified=disc.verify_streams(f,g,patches);need(disc.payload(g,start,size)==new,'Embedded whole EXE mismatch')
 # Full compare already proves all other files, pregap/audio and sector headers unchanged.
 audio=hashlib.sha256()
 with (out/'srw3.bin').open('rb') as f:
  f.seek(disc.TRACK1_END*disc.RAW)
  for b in iter(lambda:f.read(1048576),b''):audio.update(b)
 need(before=={k:digest(p) for k,p in paths.items()},'Protected input changed')
 result={'scope':'One fixed frames-only native private disc copy; opening changes not integrated','input_sha256':before,'recipe_sha256':RECIPE_SHA,'output_exe_sha256':sha(new),'output_exe_bytes':len(new),'changed_exe_bytes':count,'changed_table_words':70,'changed_code_words':4,'owned_exe_spans':allowed,'font_bytes_preserved':90112,'logical_maps_verified':71,'logical_maps_unchanged':70,'all_decoded_maps_independently_verified':True,'aliases_verified':[[16,17],[63,69]],'pool_tail_preserved_bytes':67,'iso_entries':len(entries),'disc_verification':verified,'sector_headers_and_subheaders_unchanged':True,'independent_edc_p_q_verified':True,'all_other_files_unchanged':True,'audio_and_pregap_sha256':audio.hexdigest(),'audio_and_pregap_bytes':disc.IMAGE_SIZE-disc.TRACK1_END*disc.RAW,'inputs_unchanged':True}
 with (out/'build.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps(result,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();build(a.label)
