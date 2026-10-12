#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Single nine-payload-byte title candidate on the pinned opening/frames native base."""
import argparse,hashlib,importlib.util,json,os,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];PRIVATE=HERE.parent/'private';BASE=ROOT/'ui-integrated/opening-frames/private/build-01'
def need(v,s):
 if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def load(p,n,h=None):
 if h:need(digest(p)==h,'Source identity '+n)
 sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m);return m
def fresh(p):
 p=Path(os.path.abspath(p));need(p.resolve()==p and PRIVATE in p.parents and not os.path.lexists(p),'Fresh private unaliased output');return p
def at(b,a,n):return b[a-0x8000f800:a-0x8000f800+n]
def word(b,a):return struct.unpack('<I',at(b,a,4))[0]
def patch_exe(old):
 gates=[(0x80010c77,bytes((0x81,0x12,0x96)),bytes((3,2,0))),(0x80010c7c,bytes((0,)),bytes((1,))),(0x800a5c08,struct.pack('<I',0x0c015504),bytes(4))]
 new=bytearray(old);allowed=set()
 for a,src,dst in gates:
  need(at(old,a,len(src))==src,'Original code gate '+hex(a));o=a-0x8000f800;new[o:o+len(dst)]=dst;allowed.update(range(o,o+len(dst)))
 need({i for i,(a,b)in enumerate(zip(old,new))if a!=b}==allowed and len(allowed)==8,'Exact eight EXE bytes')
 need(word(new,0x800a5c0c)==0x00852025 and word(new,0x800a5c14)==0x24026001,'Delay slot and VM return')
 return bytes(new),sorted(allowed)
def build(label):
 need(label and all(c.isalnum()or c in '-_'for c in label),'Label')
 paths={'base_exe':BASE/'boot.exe','base_sce':BASE/'3_SCE.BIN','base_disc':BASE/'srw3.bin','base_cue':BASE/'srw3.cue','base_manifest':BASE/'build.json','original_exe':ROOT/'private/inputs/ps1-extracted/boot.exe','original_disc':ROOT/'private/inputs/disc/srw3.bin','map_eff':ROOT/'private/episode-title-render-assets/MAP_EFF.BIN','delay_evidence':ROOT/'episode-title/render-assets/native-delay-evidence.json','disc_helper':ROOT/'opening-telop/native-disc-patch/patch_disc.py','disc_reference':ROOT/'opening-telop/native-disc-patch/test_patch_disc.py','decoder':ROOT/'ui-review/title-frames/review_boundaries.py','builder':Path(__file__)}
 for p in paths.values():need(p.is_file()and p.resolve()==p,'Unaliased input')
 before={k:digest(v)for k,v in paths.items()};m=json.loads(paths['base_manifest'].read_text())
 for k,v in {'base_exe':'5e971df4b44a5d6cf75644d0b0df42270dc79d3fa03c38c016c389526255cd84','base_sce':'64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5','base_disc':'b6601c21660834f73426fae91face69429d24d188eae3be1e982686fabac1a4a','base_cue':'461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0','map_eff':'cdd3edd8bf77dcc9f434c1ed4063081bfdf0a5b6ca928b1b4c288f1ff3fbd538','delay_evidence':'bfb4aab1e6a23f43a8675233df9babbd5742cdd7806f6fa34a00bb721abef819'}.items():need(before[k]==v,'Pinned '+k)
 need(before['original_exe']==m['input_sha256']['original_exe'] and before['original_disc']==m['input_sha256']['original_disc'],'Original source hashes')
 disc=load(paths['disc_helper'],'patch_disc','250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b');ref=load(paths['disc_reference'],'native_title_edc','fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42');dec=load(paths['decoder'],'native_title_decoder','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e')
 old=paths['base_exe'].read_bytes();new,changed=patch_exe(old);eff=paths['map_eff'].read_bytes();need(len(eff)==53889 and eff[0x1ac5]==102,'Whole raw job input');ne=bytearray(eff);ne[0x1ac5]=180;ne=bytes(ne);need([i for i,(a,b)in enumerate(zip(eff,ne))if a!=b]==[0x1ac5],'Exact one raw job byte')
 need(new[:2048]==old[:2048] and len(new)==len(old)==1230848,'EXE header/size')
 need(new[892844:893260]==old[892844:893260] and sha(new[892844:893260])==m['opening_callback_sha256'],'Opening callback preserved')
 need(at(new,0x80038148,90112)==at(paths['original_exe'].read_bytes(),0x80037fa4,90112),'Original font bytes preserved')
 for i in range(71):
  a=0x80036ea8+i*4;t=a+word(new,a);ot=a+word(old,a);need(t==ot,'UI map address unchanged');need(dec.decode_lz(at(new,t+4,8192))[0]==dec.decode_lz(at(old,ot+4,8192))[0],'UI map content unchanged')
 out=fresh(PRIVATE/label);patches={};targets=[('SLPS_025.30',230042,len(old),old,new),('THIRD/MAP_EFF.BIN',232428,len(eff),eff,ne)]
 with disc.read_regular(paths['base_disc'])as f:
  entries=disc.iso_entries(f,set())
  for name,start,size,src,dst in targets:
   row=entries[name];need((row['lba'],row['size'],row['directory'])==(start,size,False),'ISO extent '+name);need(disc.payload(f,start,size)==src,'Base embedded input '+name)
   end_lba=start+(size+2047)//2048
   for other,r in entries.items():
    if other!=name:need(end_lba<=r['lba']or r['lba']+(r['size']+2047)//2048<=start,'Overlapping ISO extent')
   for o in range(0,size,2048):
    end=min(o+2048,size)
    if src[o:end]==dst[o:end]:continue
    lba=start+o//2048;s=disc.read_sector(f,lba);disc.validate_sector(s,lba);b=bytearray(s);b[24:24+end-o]=dst[o:end];b=disc.regenerated(b)
    need(s[:24]==b[:24]and s[24+end-o:2072]==b[24+end-o:2072],'Header/subheader/padding');need(b==ref.reference_sector(lba,b[24:2072],b[18])and s==ref.reference_sector(lba,s[24:2072],s[18]),'Independent EDC/P/Q');need(lba not in patches,'Sector alias');patches[lba]=b
  need(sorted(patches)==[230044,230342,232431],'Three media sectors')
  out.mkdir()
  for name,data in [('boot.exe',new),('MAP_EFF.BIN',ne),('3_SCE.BIN',paths['base_sce'].read_bytes()),('srw3.cue',paths['base_cue'].read_bytes())]:
   with(out/name).open('xb')as g:g.write(data)
  with(out/'srw3.bin').open('xb')as g:
   f.seek(0)
   for lba in range(disc.IMAGE_SIZE//2352):
    b=f.read(2352);need(len(b)==2352,'Source length');g.write(patches.get(lba,b))
  with(out/'srw3.bin').open('rb')as g:
   verified=disc.verify_streams(f,g,patches)
   for name,start,size,src,dst in targets:need(disc.payload(g,start,size)==dst,'Embedded whole output '+name)
   need(disc.payload(g,232093,684344)==paths['base_sce'].read_bytes(),'Existing scenario changes retained')
 after={k:digest(v)for k,v in paths.items()};need(before==after,'Protected source changed')
 r={'scope':'One native nine-payload-byte title candidate on integrated opening/frames base','input_sha256':before,'after_sha256':after,'inputs_unchanged':True,'output_exe_sha256':sha(new),'output_job_sha256':sha(ne),'output_sce_sha256':before['base_sce'],'changed_exe_offsets':changed,'changed_exe_bytes':8,'changed_job_offsets':[0x1ac5],'changed_job_bytes':1,'logical_payload_changes':9,'job_codec':'raw, no compression','job_extent':{'lba':232428,'bytes':53889},'delay_updates':{'original':102,'candidate':180,'reference':'F title job delay operand; no same-readable-duration claim'},'all_71_ui_maps_preserved':True,'font_bytes_preserved':90112,'opening_callback_bytes_preserved':416,'scenario_unchanged_from_integrated_base':True,'independent_edc_p_q':True,'sector_headers_and_padding_unchanged':True,'disc_verification':verified,'all_other_sectors_identical_to_base':True}
 (out/'build.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');a=p.parse_args();build(a.label)
