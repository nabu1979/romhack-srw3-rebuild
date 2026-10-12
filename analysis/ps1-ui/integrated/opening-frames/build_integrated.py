#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compose two pinned private candidates; preserve original extents and all other bytes."""
import argparse,hashlib,importlib.util,json,os,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; PRIVATE=HERE.parent/'private'
def need(v,s):
 if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def load(p,n,h=None):
 if h:need(digest(p)==h,'Source identity '+n)
 sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m);return m
def fresh(p):
 p=Path(os.path.abspath(p));need(p.resolve()==p and PRIVATE in p.parents and not os.path.lexists(p),'Fresh private unaliased output');return p
def read_at(b,a,n):
 o=a-0x8000f800;need(0<=o<=len(b)-n,'Read range');return b[o:o+n]
def word(b,a):return struct.unpack('<I',read_at(b,a,4))[0]
def merge(old,opening,frames):
 need(len(old)==len(opening)==len(frames),'EXE length')
 o={i for i,(a,b) in enumerate(zip(old,opening)) if a!=b};f={i for i,(a,b) in enumerate(zip(old,frames)) if a!=b}
 need(not o&f,'Changed byte conflict');need(o and f,'Missing candidate changes')
 out=bytearray(frames)
 for i in o:out[i]=opening[i]
 need(all((out[i]==frames[i] if i in f else out[i]==opening[i] if i in o else out[i]==old[i]) for i in range(len(old))),'Union verification')
 return bytes(out),o,f

def build(label):
 need(label and all(c.isalnum() or c in '-_' for c in label),'Label')
 paths={'original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','original_sce':ROOT/'private/inputs/ps1-extracted/3_SCE.BIN','original_disc':ROOT/'private/inputs/disc/srw3.bin','cue':ROOT/'private/inputs/disc/srw3.cue','opening_exe':ROOT/'opening-telop/native-fastforward/private/candidate-copy-v3/boot.exe','opening_sce':ROOT/'opening-telop/native-fastforward/private/candidate-copy-v3/3_SCE.BIN','frames_exe':ROOT/'frames/native-prototype/private/build-01/boot.exe','frames_manifest':ROOT/'frames/native-prototype/private/build-01/build.json','opening_manifest':ROOT/'opening-telop/native-disc-patch/disc-copy-v3-manifest.json','delivery_validation':ROOT/'private/native-delivery-v3/validation.json','frames_builder':ROOT/'frames/native-prototype/public/build_native.py','disc_helper':ROOT/'opening-telop/native-disc-patch/patch_disc.py','disc_reference':ROOT/'opening-telop/native-disc-patch/test_patch_disc.py','independent_decoder':ROOT/'ui-review/title-frames/review_boundaries.py','opening_builder':ROOT/'opening-telop/native-fastforward/build_hook.py','recipe':ROOT/'frames/repack-assessment/public/relocation_recipe.json'}
 for p in paths.values():need(p.is_file() and p.resolve()==p,'Input file')
 before={k:digest(p) for k,p in paths.items()};fm=json.loads(paths['frames_manifest'].read_text());om=json.loads(paths['opening_manifest'].read_text())
 need(before['original_exe']==fm['input_sha256']['third_exe']==om['replacements'][0]['old_sha256'],'Original EXE identity');need(before['frames_exe']==fm['output_exe_sha256']=='b47a154ec02b8098fee1c12a8982e4f25ebfe7d4b0344168c55e97504dcb07c4','Frames input');need(before['opening_exe']==om['replacements'][0]['new_sha256']=='0fa3f38378764051d11dc105381bda3ad2836ee1e7699693a14262d65ecf2c30','Opening input');need(before['opening_sce']==om['replacements'][1]['new_sha256']=='64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5','Scenario input')
 fr=load(paths['frames_builder'],'fixed_frames_builder');rv=load(paths['independent_decoder'],'integration_decoder','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e');hook=load(paths['opening_builder'],'integration_hook','cbffde0b35be0a288b4783b749e767d30ad12cb26f03a84dd54279b6a7999245')
 old=paths['original_exe'].read_bytes();opening=paths['opening_exe'].read_bytes();frames=paths['frames_exe'].read_bytes();new,oc,fc=merge(old,opening,frames)
 oscope=om['candidate_contract']['SLPS_025.30']['allowed_spans'];fscope=fm['owned_exe_spans'];need(not any(max(a,c)<min(b,d) for a,b in oscope for c,d in fscope),'Owned range conflict');need(len(oc)==323 and len(fc)==69682,'Pinned changed counts')
 fr.check_owned(old,opening,oscope);fr.check_owned(old,frames,fscope)
 cb=hook.generate()[0];need(len(cb)==416 and new[892844:893260]==opening[892844:893260]==cb,'Opening callback exact')
 need(fr.read_at(new,0x80038148,90112)==fr.read_at(old,0x80037fa4,90112),'Rawfont unchanged');need(fr.word(new,0x80038144)==0x80038148,'Font pointer');need(new[:2048]==old[:2048],'EXE header')
 recipe=json.loads(paths['recipe'].read_text())
 for i,r in enumerate(recipe['map_table']['all_71_old_new_resolutions']):
  a=int(r['entry'],0);t=a+fr.word(new,a);raw,_=rv.decode_lz(fr.read_at(new,t+4,8192));orig,_=rv.decode_lz(fr.read_at(old,int(r['old_target'],0)+4,8192));need(sha(raw)==recipe['decoded_contract']['resource0_decoded_sha256'] if i==0 else raw==orig,'Decoded map '+str(i))
 oldsc=paths['original_sce'].read_bytes();sc=paths['opening_sce'].read_bytes();need(len(sc)==len(oldsc),'SCE size');need([i for i,(a,b) in enumerate(zip(oldsc,sc)) if a!=b]==[12918,12920,12922,12924,12926,12928],'Six scenario bytes')
 disc=load(paths['disc_helper'],'patch_disc','250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b');dt=load(paths['disc_reference'],'integrated_disc_reference','fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42');need(before['original_disc']==disc.IMAGE_HASH and before['cue']==disc.CUE_HASH,'Disc and cue')
 out=fresh(PRIVATE/label);patches={}
 with disc.read_regular(paths['original_disc']) as f:
  entries=disc.iso_entries(f,set())
  for name,src,dst in [('SLPS_025.30',old,new),('THIRD/3_SCE.BIN',oldsc,sc)]:
   start,size,_=disc.TARGETS[name];need(disc.payload(f,start,size)==src,'Original extent')
   for off in range(0,size,disc.DATA):
    end=min(off+disc.DATA,size)
    if src[off:end]==dst[off:end]:continue
    lba=start+off//disc.DATA;s=disc.read_sector(f,lba);disc.validate_sector(s,lba);b=bytearray(s);b[24:24+end-off]=dst[off:end];b=disc.regenerated(b)
    need(s[:24]==b[:24] and s[24+end-off:2072]==b[24+end-off:2072],'Headers/file padding');need(b==dt.reference_sector(lba,b[24:2072],b[18]) and s==dt.reference_sector(lba,s[24:2072],s[18]),'Independent EDC P Q');patches[lba]=b
  need(len(patches)==52,'52 disjoint changed sectors');out.mkdir()
  for name,data in [('boot.exe',new),('3_SCE.BIN',sc),('srw3.cue',paths['cue'].read_bytes())]:
   with (out/name).open('xb') as g:g.write(data)
  with (out/'srw3.bin').open('xb') as g:
   f.seek(0)
   for lba in range(disc.IMAGE_SIZE//disc.RAW):
    b=f.read(disc.RAW);need(len(b)==disc.RAW,'Source size');g.write(patches.get(lba,b))
  with (out/'srw3.bin').open('rb') as g:
   verified=disc.verify_streams(f,g,patches)
   for name,data in [('SLPS_025.30',new),('THIRD/3_SCE.BIN',sc)]:need(disc.payload(g,*disc.TARGETS[name][:2])==data,'Embedded whole file')
 need(before=={k:digest(p) for k,p in paths.items()},'Protected input changed')
 r={'scope':'Integrated opening and F-style frames private trial; not all-feature completion','input_sha256':before,'output_exe_sha256':sha(new),'output_sce_sha256':sha(sc),'output_exe_bytes':len(new),'changed_exe_bytes':len(oc|fc),'opening_changed_exe_bytes':len(oc),'frames_changed_exe_bytes':len(fc),'changed_byte_intersection':0,'owned_span_intersection':0,'owned_exe_spans':fscope+oscope,'opening_callback_bytes':416,'opening_callback_sha256':sha(cb),'opening_callback_exact':True,'scenario_changed_bytes':6,'font_bytes_preserved':90112,'logical_maps_verified':71,'logical_maps_unchanged':70,'disc_verification':verified,'iso_entries':len(entries),'sector_headers_subheaders_unchanged':True,'independent_edc_p_q_verified':True,'all_other_files_audio_and_pregap_unchanged':True,'inputs_unchanged':True}
 (out/'build.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ('owned_exe_spans','input_sha256','disc_verification')},indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();build(a.label)
