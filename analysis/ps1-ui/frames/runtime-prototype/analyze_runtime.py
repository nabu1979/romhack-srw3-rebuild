#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare a bounded matched pair; emit hashes/counts only. Raw assets stay private."""
import argparse,hashlib,json,struct
from pathlib import Path

def need(v,s):
 if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def events(p):return [json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
def primitives(b):
 p=0;out=[]
 while p<len(b):
  need(p+16<=len(b),'Truncated primitive header');f,ra,a,n=struct.unpack_from('<4I',b,p);p+=16
  need(0<n<=64 and n%4==0 and p+n<=len(b),'Primitive length');out.append((f,ra,a,b[p:p+n]));p+=n
 return out

def uploaded_pixels(atlas):
 need(len(atlas)==17252,'Atlas decoded size')
 n,aux=struct.unpack_from('>HH',atlas);need((n,aux)==(176,512),'Atlas header')
 pixels=atlas[4+2*n+aux:];out=bytearray(14336)
 for tile in range(448):
  for y in range(8):
   for x in range(4):
    v=pixels[tile*32+y*4+x];out[(tile//32*8+y)*128+(tile%32)*4+x]=(v>>4)|((v&15)<<4)
 return bytes(out)

def border(capture,atlas,tilemap,y0):
 need(len(capture)==320*232*2 and len(atlas)==17252 and len(tilemap)==656,'Shape')
 n,aux=struct.unpack_from('>HH',atlas);pal=struct.unpack_from('>'+str(n)+'H',atlas,4);pix=atlas[4+2*n+aux:];cells=struct.unpack_from('>320H',tilemap,16)
 match=bad=transparent=0
 for y in range(64):
  for x in range(320):
   if not(y<8 or y>=56 or x<8 or x>=312):continue
   c=cells[(y//8)*40+x//8];v=pix[(c&4095)*32+(y%8)*4+x%8//2];ci=(v>>4) if x%2==0 else(v&15)
   if not ci:transparent+=1;continue
   expected=pal[(c>>12)*16+ci]&32767;got=struct.unpack_from('<H',capture,((y+y0)*320+x)*2)[0]&32767
   if expected==got:match+=1
   else:bad+=1
 return {'matched':match,'mismatched':bad,'transparent_excluded':transparent}

def analyze(base,cand):
 be,ce=events(base),events(cand);br=json.loads((base/'run.json').read_text());cr=json.loads((cand/'run.json').read_text())
 for r,e in [(br,be),(cr,ce)]:
  need(r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Successful bounded run required')
  need(e[-1]['kind']=='complete' and e[-1]['reason']=='upper/lower/face progression, both closed plus120','Bounded completion required')
  need(e[-1]['conflicts']==0,'Non-target selected-asset consumer observed')
  need(e[-1]['atlas_loads']==2 and e[-1]['upper_seen'] and e[-1]['lower_seen'],'Atlas/layer coverage')
  need(e[-1]['frame']==e[-1]['closed']+120,'Close tail')
 keykinds={'controller','exe_entry','atlas_loader','gpu_transfer','resource_resolved','template','portrait_setup','dialogue_setup','vm_fetch','vm_return','sound_enqueue','sequence_play','sequence_volume','voice_handler','voice_stop_handler','both_closed','map_copy_completed'}
 def path(e):return [{k:v for k,v in x.items() if k!='seq'} for x in e if x['kind'] in keykinds]
 need(path(be)==path(ce),'Control/resource/transfer sequence mismatch')
 bp=primitives((base/'primitives.bin').read_bytes());cp=primitives((cand/'primitives.bin').read_bytes());need(len(bp)==len(cp),'Primitive count')
 same=frameonly=other=0;changed_geometry=0;newslotuses=0;newbankuses=0
 for b,c in zip(bp,cp):
  need(b[:3]==c[:3] and len(b[3])==len(c[3]),'Primitive scheduling/address/size')
  if b[3]==c[3]:same+=1
  elif b[1]==0x800715d4 and len(b[3])>=12 and b[3][:8]==c[3][:8] and b[3][12:]==c[3][12:]:frameonly+=1
  else:other+=1
  if len(c[3])>=12 and c[3][3]&0xfc in (0x64,0x74,0x7c):
   clut=struct.unpack_from('<H',c[3],10)[0]
   if clut==0x7a47:newbankuses+=1
   # Full tpage state is not inferred from sprite bytes alone.
 need(other==0,'Non-frame primitive payload differs')
 captures=[];facegeom=set();facepal={0:set(),1:set()};outside=0;font_equal=0;palette_other_equal=0;facepixel_differences=0
 for p in sorted(base.glob('capture-*.json')):
  q=cand/p.name;need(q.exists(),'Matched capture missing');bm=json.loads(p.read_text());cm=json.loads(q.read_text());need(bm==cm,'Capture geometry/state')
  stem=p.stem;bi=(base/(stem+'.pixels')).read_bytes();ci=(cand/(stem+'.pixels')).read_bytes();bu=(base/(stem+'.ui')).read_bytes();cu=(cand/(stem+'.ui')).read_bytes()
  need(len(bi)==len(ci)==148480,'Screenshot dimensions')
  rows=[]
  for layer,y in [(0,152),(1,8)]:
   if bm['state']['layers'][str(layer)]['active']:
    rows.extend(range(y,y+64));bb=layer*0xed4
    fy=164 if layer==0 else 20
    facepixel_differences+=sum(bi[(yy*320+xx)*2:(yy*320+xx)*2+2]!=ci[(yy*320+xx)*2:(yy*320+xx)*2+2] for yy in range(fy,fy+40) for xx in range(8,48))
    for db in (0,1):
     off=bb+0x5ec+db*20;need(bu[off+4:off+20]==cu[off+4:off+20],'Face primitive identity');facegeom.add((layer,db,*struct.unpack_from('<hh',cu,off+8),*struct.unpack_from('<HH',cu,off+16),struct.unpack_from('<H',cu,off+14)[0]))
  for y in range(232):
   if y not in rows:outside+=sum(bi[i:i+2]!=ci[i:i+2] for i in range(y*640,(y+1)*640,2))
  bfont=(base/(stem+'.font')).read_bytes();cfont=(cand/(stem+'.font')).read_bytes();need(bfont==cfont,'Font raster differs');font_equal+=1
  bpal=(base/(stem+'.palette')).read_bytes();cpal=(cand/(stem+'.palette')).read_bytes();off=0x1200+7*32;need(bpal[:off]==cpal[:off] and bpal[off+32:]==cpal[off+32:],'Non-bank7 palette differs');palette_other_equal+=1
  for layer in (0,1):facepal[layer].add(sha(cpal[0x1400+layer*512:0x1420+layer*512]))
  if all(bm['state']['layers'][str(l)]['active'] for l in (0,1)):
   results={str(l):border(ci,(cand/'candidate_atlas.bin').read_bytes(),(cand/'candidate_map.bin').read_bytes(),y) for l,y in [(0,152),(1,8)]}
   captures.append({'frame':bm['frame'],'border':results,'pixel_sha256':sha(ci)})
 need(outside==0,'Pixels changed outside active frames')
 good=[x for x in captures if all(v['mismatched']==0 and v['matched']>5000 for v in x['border'].values())]
 need(good,'No representative matching F border')
 oa=(base/'atlas-before.bin').read_bytes();ca=(cand/'atlas-after.bin').read_bytes();need(len(oa)==len(ca)==17252,'Atlas size preserved')
 allowed=set(range(228,260))|set(range(9156,9892));need(all(x==y or i in allowed for i,(x,y) in enumerate(zip(oa,ca))),'Atlas changed outside selected ranges')
 need((base/'loaded-exe.payload').read_bytes()==(cand/'loaded-exe.payload').read_bytes(),'Loaded executable differs')
 bupload=(base/'atlas-upload-5668.bin').read_bytes();cupload=(cand/'atlas-upload-5668.bin').read_bytes()
 need(bupload==uploaded_pixels(oa) and cupload==uploaded_pixels(ca),'Natural GPU upload does not match decoded assets')
 need((base/'atlas-upload-1672.bin').read_bytes()==(cand/'atlas-upload-1672.bin').read_bytes()==uploaded_pixels(oa),'Initial boot atlas changed')
 return {'scope':'Matched natural cold-boot baseline/candidate pair; conditional bank7 RAM injection; not a disc patch','runs':{'baseline':{k:v for k,v in br.items() if k not in ('input_sha256',)},'candidate':{k:v for k,v in cr.items() if k not in ('input_sha256',)}},'completion':{'frames':ce[-1]['frame'],'both_closed':ce[-1]['closed'],'close_tail':120,'atlas_loader_count':ce[-1]['atlas_loads'],'map_copies':ce[-1]['map_copies'],'portrait_setup_calls':ce[-1]['portrait_calls'],'ram_bytes_written':ce[-1]['write_bytes']},'comparisons':{'control_resource_transfer_events_equal':len(path(be)),'all_primitive_count':len(bp),'identical_primitives':same,'frame_uv_clut_only_differences':frameonly,'other_primitive_differences':other,'pixels_changed_outside_active_frames':outside,'font_capture_pairs_equal':font_equal,'palette_other_than_bank7_capture_pairs_equal':palette_other_equal,'natural_atlas_uploads_match_all_448_tiles':True,'initial_boot_atlas_unchanged':True,'observed_non_target_map_conflicts':0,'face_rectangle_pixel_differences':facepixel_differences,'face_geometry':sorted(facegeom),'face_palette_hash_counts':{str(k):len(v) for k,v in facepal.items()},'candidate_bank7_sprite_uses':newbankuses,'fully_matching_both_frame_captures':len(good),'representative_captures':[good[0],good[len(good)//2],good[-1]]},'hashes':{'original_atlas':sha(oa),'candidate_atlas':sha(ca),'baseline_events':sha((base/'events.jsonl').read_bytes()),'candidate_events':sha((cand/'events.jsonl').read_bytes()),'baseline_primitives':sha((base/'primitives.bin').read_bytes()),'candidate_primitives':sha((cand/'primitives.bin').read_bytes())},'limits':['Selected zero slots and bank7 are conditional experimental choices, not proven permanently free.','Original bank7 is replaced; ten other atlas banks and font bank3 are preserved.','No manual restoration: stop after both closed plus120; ownership/release beyond this scene unproven.','GPU observation covers established LoadImage/StoreImage/MoveImage and AddPrim paths; not every raw DMA writer.','No hardware or other-scene/integrated regression; this is script-assisted RAM injection only.']}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=analyze(a.baseline,a.candidate)
 with a.output.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
 print('PASS: bounded matched-pair RAM injection and rendered frame comparison')
