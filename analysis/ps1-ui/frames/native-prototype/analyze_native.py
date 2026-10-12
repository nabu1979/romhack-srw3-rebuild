#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Strict finite native regression. Numerical/hash report only; raw data private."""
import argparse,collections,copy,json,struct
from pathlib import Path
from build_native import ROOT,PRIVATE,need,load,sha,digest,read_at
def pixels_equal(a,b,label):need(a==b,label)
def normalize(value,relocations,counts=None,key=''):
 if isinstance(value,dict):return {k:normalize(v,relocations,counts,k) for k,v in value.items()}
 if isinstance(value,list):return [normalize(v,relocations,counts,key) for v in value]
 if key=='font' and value==0x80038148:
  if counts is not None:counts['font_pointer']+=1
  return 0x80037fa4
 if key=='record' and value in relocations:
  if counts is not None:counts['compressed_map_record']+=1
  return relocations[value]
 return value
def compare_event_paths(before,after,asynchronous_kinds=frozenset({'controller'})):
 need(len(before)==len(after),'Control event length');pc_differences=[]
 for a,b in zip(before,after):
  aa,bb=dict(a),dict(b)
  if aa.get('kind')==bb.get('kind') and aa.get('kind') in asynchronous_kinds:
   oldpc,newpc=aa.pop('pc'),bb.pop('pc')
   if oldpc!=newpc:pc_differences.append({'frame':aa['frame'],'old_pc':hex(oldpc),'new_pc':hex(newpc)})
  need(aa==bb,'Control event/game state differs')
 return pc_differences

def border_pixels(atlas,tilemap):
 n,aux=struct.unpack_from('>HH',atlas);pal=struct.unpack_from('>'+str(n)+'H',atlas,4);tiles=atlas[4+n*2+aux:];cells=struct.unpack_from('>320H',tilemap,16);out=[]
 for y in range(64):
  for x in range(320):
   if not(y<8 or y>=56 or x<8 or x>=312):continue
   c=cells[(y//8)*40+x//8];z=tiles[(c&4095)*32+y%8*4+x%8//2];i=(z>>4) if x%2==0 else(z&15)
   if i:out.append((x,y,pal[(c>>12)*16+i]&32767))
 return out
def check_border(pixels,expected,y0):
 for x,y,p in expected:need(struct.unpack_from('<H',pixels,((y+y0)*320+x)*2)[0]&32767==p,'F border pixel mismatch')
 return len(expected)
def check_face_outside(before,after,active):
 need(len(before)==len(after)==148480,'Capture shape');rows=set();faces=0
 for layer,y in [(0,152),(1,8)]:
  if active[layer]:
   rows.update(range(y,y+64));fy=164 if layer==0 else 20
   for yy in range(fy,fy+40):pixels_equal(before[(yy*320+8)*2:(yy*320+48)*2],after[(yy*320+8)*2:(yy*320+48)*2],'Face pixel mismatch');faces+=40
 for y in range(232):
  if y not in rows:pixels_equal(before[y*640:(y+1)*640],after[y*640:(y+1)*640],'Outside frame pixel mismatch')
 return faces

def check_text_colors(before,after,palette,active):
 need(len(before)==len(after)==148480 and len(palette)==16384,'Text capture shape')
 colors={v&32767 for v in struct.unpack_from('<16H',palette,0x1200+3*32)[1:] if v&32767};checked=0
 for layer,y in ((0,152),(1,8)):
  if not active[layer]:continue
  for yy in range(y+8,y+56):
   for x in range(56,312):
    i=(yy*320+x)*2;a=struct.unpack_from('<H',before,i)[0]&32767;b=struct.unpack_from('<H',after,i)[0]&32767
    if a in colors or b in colors:need(a==b,'Font-color text pixel mismatch');checked+=1
 return checked

def analyze(base,native,ram):
 prev=load(ROOT/'frames/runtime-prototype/public/analyze_runtime.py','previous_frame_analyzer','45377979d6eccb1036000ef4ac520d13bf17626dfc0326833241eeb6a86138c2')
 br=json.loads((base/'run.json').read_text());nr=json.loads((native/'run.json').read_text());be=prev.events(base);ne=prev.events(native);re=prev.events(ram)
 for r,e in ((br,be),(nr,ne)):
  need(r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Successful run required');need(e[-1]['kind']=='complete' and e[-1]['reason']=='upper/lower/face progression, both closed plus120','Bounded completion');need(e[-1]['conflicts']==0 and e[-1]['upper_seen'] and e[-1]['lower_seen'] and e[-1]['atlas_loads']==2,'Scene ownership/coverage');need(e[-1]['frame']==e[-1]['closed']+120,'Close tail')
 need(nr['ram_injection'] is False and nr['pc_or_register_writes']==0 and nr['snapshot_restore'] is False and nr['external_executable'] is False and ne[-1]['write_bytes']==0,'Native-only execution')
 recipe=json.loads((ROOT/'frames/repack-assessment/public/relocation_recipe.json').read_text());relocations={int(x['new_target'],0):int(x['old_target'],0) for x in recipe['map_table']['all_71_old_new_resolutions']};counts=collections.Counter()
 # 16/17 share decoded identity; target record16 is canonical for new dedup alias.
 relocations[0x8004ea2b]=0x8004e922
 kinds={'controller','exe_entry','atlas_loader','gpu_transfer','resource_resolved','template','portrait_setup','dialogue_setup','vm_fetch','vm_return','sound_enqueue','sequence_play','sequence_volume','voice_handler','voice_stop_handler','both_closed','map_copy_completed'}
 def selected(events):return [{k:v for k,v in x.items() if k!='seq'} for x in events if x['kind'] in kinds and not(x['kind']=='resource_resolved' and x['frame']<8400)]
 bpath=selected(be);npath=selected(ne);normalized=normalize(npath,relocations,counts)
 sampled_pc_differences=compare_event_paths(bpath,normalized)
 def common(events):
  out=[]
  for row in events:
   if row['kind'] in ('observer_armed','native_map_verified','menu_capture'):continue
   x={k:v for k,v in row.items() if k!='seq'}
   if x['kind'] in ('atlas_postdecode_passthrough','atlas_postdecode','atlas_native_postdecode'):
    x['kind']='atlas_decode_observation'
    for k in ('loader','pixelbase','changed_bytes'):x.pop(k,None)
   out.append(x)
  return out
 bc=common(be);nc=normalize(common(ne),relocations)
 all_pc_differences=compare_event_paths(bc,nc,frozenset({'controller','progress','state_change','map_change','complete','both_closed'}))
 pc_by_kind=collections.Counter(a['kind'] for a,b in zip(bc,nc) if a.get('pc')!=b.get('pc'))
 bp=prev.primitives((base/'primitives.bin').read_bytes());np=prev.primitives((native/'primitives.bin').read_bytes());rp=prev.primitives((ram/'primitives.bin').read_bytes());need(np==rp,'Native draw primitives differ from bounded RAM reference');need(len(bp)==len(np),'Primitive length')
 same=frameonly=0
 for b,n in zip(bp,np):
  need(b[:3]==n[:3] and len(b[3])==len(n[3]),'Primitive scheduling/address/size')
  if b[3]==n[3]:same+=1
  else:need(b[1]==0x800715d4 and b[3][:8]==n[3][:8] and b[3][12:]==n[3][12:],'Non-frame primitive changed');frameonly+=1
 review=load(ROOT/'ui-review/title-frames/review_boundaries.py','native_independent_decoder','9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e');f=(ROOT/'private/f-ui-reference/extracted/boot.exe').read_bytes();need(sha(f)=='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d','F identity')
 fa,_=review.decode_lz(read_at(f,0x80036bb0,8192));fm,_=review.decode_lz(read_at(f,0x8004d8b8,8192));expected=border_pixels(fa,fm);need(len(expected)==5882,'F opaque outer border count')
 capnames=sorted(p.stem for p in base.glob('capture-*.json'))+['initial','final'];need(set(capnames)==set(p.stem for p in native.glob('capture-*.json'))|{'initial','final'},'Complete capture set')
 borders=facepixels=textpixels=zero_raster_pairs=0;layers=collections.Counter();capture_hashes=[]
 for stem in capnames:
  bm=json.loads((base/(stem+'.json')).read_text());nm=json.loads((native/(stem+'.json')).read_text());rm=json.loads((ram/(stem+'.json')).read_text());need(bm==normalize(nm,relocations) and rm==normalize(nm,relocations),'Capture metadata/game state differs')
  b=(base/(stem+'.pixels')).read_bytes();n=(native/(stem+'.pixels')).read_bytes();r=(ram/(stem+'.pixels')).read_bytes();pixels_equal(n,r,'Native screen differs from matched RAM reference')
  active={l:bm['state']['layers'][str(l)]['active'] for l in (0,1)};facepixels+=check_face_outside(b,n,active)
  for layer,y in ((0,152),(1,8)):
   if active[layer]:borders+=check_border(n,expected,y);layers[layer]+=1
  font_before=(base/(stem+'.font')).read_bytes();font_after=(native/(stem+'.font')).read_bytes();pixels_equal(font_before,font_after,'Font raster mismatch');zero_raster_pairs+=not any(font_before)
  bpal=(base/(stem+'.palette')).read_bytes();npal=(native/(stem+'.palette')).read_bytes();off=0x1200+7*32;pixels_equal(bpal[:off]+bpal[off+32:],npal[:off]+npal[off+32:],'Non-bank7 palette mismatch');textpixels+=check_text_colors(b,n,bpal,active)
  bu=(base/(stem+'.ui')).read_bytes();nu=(native/(stem+'.ui')).read_bytes()
  for layer in (0,1):
   for db in (0,1):
    o=layer*0xed4+0x5ec+db*20;pixels_equal(bu[o+4:o+20],nu[o+4:o+20],'Face geometry/primitive mismatch')
  capture_hashes.append({'frame':nm['frame'],'pixel_sha256':sha(n)})
 need(borders>0 and all(layers.values()),'F border coverage')
 atlas=(native/'candidate_atlas.bin').read_bytes();oldatlas=(native/'original_atlas.bin').read_bytes()
 for i in (1,2):pixels_equal((native/('atlas-natural-'+str(i)+'.bin')).read_bytes(),atlas,'Naturally decoded atlas')
 for frame in (1672,5668):pixels_equal((native/('atlas-upload-'+str(frame)+'.bin')).read_bytes(),prev.uploaded_pixels(atlas),'Native GPU upload')
 need((base/'atlas-upload-1672.bin').read_bytes()!= (native/'atlas-upload-1672.bin').read_bytes(),'Initial atlas change must be acknowledged')
 pixels_equal((native/'loaded-exe.payload').read_bytes(),(PRIVATE/'build-01/boot.exe').read_bytes()[2048:],'Natural EXE payload')
 startup=prev.primitives((native/'startup-primitives.bin').read_bytes());menu=[p for p in startup if 4800<=p[0]<=5390];bank7=sum(len(p[3])>=12 and p[3][3]&0xfc in (0x64,0x74,0x7c) and struct.unpack_from('<H',p[3],10)[0] in (0x7a47,0x7ac7) for p in menu)
 menus=[]
 for frame in (4800,5355,5390):
  m=json.loads((native/('menu-'+str(frame)+'.json')).read_text());menus.append({'frame':frame,'width':m['width'],'height':m['height'],'pixel_sha256':sha((native/('menu-'+str(frame)+'.pixels')).read_bytes()),'font_pointer':m['state']['font']})
 return {'scope':'Frames-only fixed native private disc, one natural cold boot; opening native changes not integrated','run':{k:v for k,v in nr.items() if k!='input_sha256'},'completion':{'frames':ne[-1]['frame'],'both_closed':ne[-1]['closed'],'close_tail':120,'atlas_loads':2,'target_map_loads':ne[-1]['map_copies'],'portrait_calls':ne[-1]['portrait_calls'],'runtime_ram_write_bytes':0},'comparisons':{'control_events_equal_after_declared_address_normalization':len(bpath),'normalizations':dict(counts),'game_state_difference_count':0,'common_event_records_after_explicit_metadata_normalization':len(bc),'all_common_event_other_fields_equal':True,'all_common_asynchronous_pc_differences':len(all_pc_differences),'asynchronous_pc_differences_by_kind':dict(pc_by_kind),'instruction_lockstep_claimed':False,'asynchronous_controller_vsync_pc_differences':sampled_pc_differences,'all_primitive_count':len(np),'identical_primitives_to_original':same,'frame_uv_clut_only_differences':frameonly,'native_primitives_identical_to_ram_reference':True,'capture_pairs':len(capnames),'all_native_capture_pixels_identical_to_ram_reference':True,'all_captured_raster_buffers_equal':True,'captured_raster_pairs_all_zero':zero_raster_pairs,'font_color_classified_text_pixels_checked':textpixels,'text_pixel_mismatches':0,'all_non_bank7_palette_bytes_equal':True,'face_pixels_checked':facepixels,'face_pixel_differences':0,'outside_active_frames_pixel_differences':0,'all_active_frame_borders_hard_checked':sum(layers.values()),'active_layer_captures':dict(layers),'independent_F_opaque_border_pixels_checked':borders,'border_mismatches':0,'all_71_maps_statically_verified':True,'native_map_load_verifications':sum(e['kind']=='native_map_verified' for e in ne),'non_target_map_conflicts':ne[-1]['conflicts'],'initial_boot_atlas_changed':True,'both_natural_uploads_equal_candidate_all448tiles':True},'menu':{'sampled_captures':menus,'startup_primitive_count':len(startup),'menu_window_primitives':len(menu),'menu_window_bank7_sprites':bank7,'matched_original_menu_screenshot_available':False,'known_AddPrim_menu_coverage_absent':len(menu)==0,'bank7_sprite_zero_is_not_safety_evidence':True,'visual_inspection':'Three title-menu captures show coherent logo and menu text; candidate-side observation only'},'hashes':{'candidate_events':digest(native/'events.jsonl'),'candidate_primitives':digest(native/'primitives.bin'),'candidate_loaded_payload':digest(native/'loaded-exe.payload'),'baseline_events':digest(base/'events.jsonl'),'reference_ram_events':digest(ram/'events.jsonl'),'F_atlas':sha(fa),'F_map':sha(fm)},'limits':['Original resource0 and bank7 are replaced globally; no conditional fallback.','Font and record addresses are intentionally relocated; named font/record fields are normalized. Input callbacks sample CPU PC asynchronously at VSync: their eight PC differences are separately disclosed. Across all 11806 common records, asynchronous PC differences total 685 (controller 8, state_change 673, progress 3, map_change 1); all other fields match. No instruction lockstep claim.','Startup atlas changes on first boot; three menu images were visually inspected without paired original captures. Known AddPrim has no menu-window packets, so zero observed bank7 sprites is not proof of menu resource safety.','One cold-boot scene only; no original-hardware, all-episode, battle-skip, title-skip, integrated-opening or publication-runtime regression.','The 8192-byte U+28 capture buffers include 62 all-zero and 57 nonzero pairs, so equality alone does not establish all rendered text. Text validation also compares nonzero font-bank3 color pixels in both screenshot directions, rawfont bytes/pointer, non-frame primitives, and all native pixels against the RAM reference.','No user save or original disc changed. Raw assets/screens/trace remain private.']}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=analyze(ROOT/'frames/runtime-prototype/private/baseline-02',PRIVATE/'native-01',ROOT/'frames/runtime-prototype/private/candidate-02')
 with a.output.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
 print('PASS: strict bounded native comparison')
