#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""One-candidate offline native audit. No producer imports, emulator, or writes to inputs.
All public output is original audit logic, counts, addresses and hashes.
"""
import argparse, collections, copy, hashlib, json, re, struct
from pathlib import Path

DELTA=0x8000f800
THIRD='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
F='8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
ASYNC={'controller','state_change','progress','map_change'}
KEY={'controller','exe_entry','atlas_loader','gpu_transfer','resource_resolved','template','portrait_setup','dialogue_setup','vm_fetch','vm_return','sound_enqueue','sequence_play','sequence_volume','voice_handler','voice_stop_handler','both_closed','map_copy_completed'}

def need(ok,why):
 if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(b,a,n):
 o=a-DELTA;need(0<=o<=len(b)-n,'EXE bounds');return b[o:o+n]
def u32(b,a):return struct.unpack('<I',read(b,a,4))[0]
def jsonread(p):return json.loads(p.read_text())
def events(p):return [json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]

def decode(b,a):
 """Bounded MSB-control decoder independent of the native builder/codec."""
 p=a-DELTA;start=p;flags=mask=0;out=bytearray()
 def byte():
  nonlocal p
  need(0<=p<len(b) and p-start<8192,'Compressed input bound');v=b[p];p+=1;return v
 def flag():
  nonlocal flags,mask
  if mask==0:flags=byte();mask=128
  v=bool(flags&mask);mask>>=1;return v
 while True:
  if flag():
   need(len(out)<32768,'Decoded bound');out.append(byte());continue
  if flag():
   t=(byte()<<8)|byte();distance=8192-(t>>3);n=t&7
   if n:n+=2
   else:
    n=byte()
    if n==0:return bytes(out),p-start
    n+=1
  else:n=2+2*flag()+flag();distance=256-byte()
  need(0<distance<=len(out) and len(out)+n<=32768,'Backreference bound')
  for _ in range(n):out.append(out[-distance])

def atlas(b):
 n,aux=struct.unpack_from('>HH',b);start=4+n*2+aux
 need(n%16==0 and len(b)==start+16384,'Atlas shape')
 return struct.unpack_from('>'+str(n)+'H',b,4),b[start:],start

def mapcells(b):
 need(len(b)==656 and b[10:12]==bytes((40,8)) and int.from_bytes(b[4:8],'big')==20,'Target map shape')
 return struct.unpack_from('>320H',b,16)

def independently_derive(old,f):
 oa,_=decode(old,0x80037040);om,_=decode(old,0x8004dfa8)
 fa,_=decode(f,0x80036bb0);fm,_=decode(f,0x8004d8b8)
 op,ot,ostart=atlas(oa);fp,ft,fstart=atlas(fa);cells=mapcells(fm)
 ids=sorted(set(c&4095 for c in cells));slots=list(range(259,282))
 need(len(ids)==23 and all(c>>12==0 for c in cells),'F tile/bank contract')
 need(all(not any(ot[s*32:(s+1)*32]) for s in slots),'Destination tiles originally nonzero')
 translated=dict(zip(ids,slots));ca=bytearray(oa)
 ca[4+7*32:4+8*32]=fa[4:36]
 for a,z in translated.items():ca[ostart+z*32:ostart+(z+1)*32]=ft[a*32:(a+1)*32]
 cm=fm[:16]+struct.pack('>320H',*(0x7000|translated[c&4095] for c in cells))
 return oa,om,fa,fm,bytes(ca),cm

def static_gate(old,new,f,r):
 need(sha(old)==THIRD and sha(f)==F,'Original identity')
 need(len(new)==len(old)==1230848 and old[:2048]==new[:2048],'EXE header/length')
 lo,hi=0x8003703c,0x800506ef
 need(r['pool_replacement']['start']==hex(lo) and r['pool_replacement']['end_exclusive']==hex(hi),'Declared pool boundary')
 need(sha(read(old,lo,hi-lo))==r['pool_replacement']['expected_original_sha256'],'Old pool recipe identity')
 need(sha(read(new,lo,hi-lo))==r['pool_replacement']['candidate_sha256'],'New pool recipe identity')
 allowed=[(lo-DELTA,hi-DELTA)];ot=[];nt=[];oldmaps=[];newmaps=[];consumed=[];changes=0
 rows=r['map_table']['all_71_old_new_resolutions'];need(len(rows)==71,'Map row count')
 for i,row in enumerate(rows):
  a=0x80036ea8+i*4;o=u32(old,a);n=u32(new,a);ot.append(a+o);nt.append(a+n)
  need(row['index']==i and int(row['entry'],0)==a and int(row['expected_old_word'],0)==o and int(row['new_word'],0)==n,'Recipe/table mismatch')
  need(int(row['old_target'],0)==a+o and int(row['new_target'],0)==a+n,'Relative map resolution')
  need(read(old,a+o,4)==read(new,a+n,4)==b'sc01','Map prefix')
  od,oc=decode(old,a+o+4);nd,nc=decode(new,a+n+4);oldmaps.append(od);newmaps.append(nd);consumed.append((a+n,4+nc))
  if i:need(od==nd,'Nonzero logical map decoded changed')
  if o!=n:allowed.append((a-DELTA,a-DELTA+4));changes+=1
 need(changes==70 and ot[44]==nt[44],'70 table words / stationary 44')
 need(nt[16]==nt[17] and oldmaps[16]==oldmaps[17] and ot[16]!=ot[17],'Exact new dedup 16/17')
 need(nt[63]==nt[69] and ot[63]==ot[69],'Existing alias 63/69')
 records=sorted(set(consumed));need(len(records)==69 and all(a+n==b for (a,n),(b,_) in zip(records,records[1:])) and records[-1][0]+records[-1][1]==0x800506ac,'Packed 69 records')
 code=r['font_code_word_updates'];need([int(x['address'],0) for x in code]==[0x80086f94,0x80086f98,0x800a5e20,0x800a5e24],'Code owner list')
 for row in code:
  a=int(row['address'],0);need(u32(old,a)==int(row['expected_old_word'],0) and u32(new,a)==int(row['new_word'],0),'Instruction recipe mismatch');allowed.append((a-DELTA,a-DELTA+4))
 for a in (0x80086f94,0x800a5e20):
  high,low=u32(new,a),u32(new,a+4)
  need(high>>16==0x3c03 and low>>16==0x8c63,'LUI/LW opcode/registers')
  need(((high&65535)<<16)+struct.unpack('<h',struct.pack('<H',low&65535))[0]==0x80038144,'Signed LUI/LW address')
 need(u32(new,0x80038144)==0x80038148,'Relocated font pointer')
 need(read(new,0x80038148,90112)==read(old,0x80037fa4,90112),'Complete rawfont')
 need(read(new,0x800506ac,67)==read(old,0x800506ac,67),'Preserved pool tail')
 diff=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
 need(all(any(a<=i<z for a,z in allowed) for i in diff),'EXE unowned byte')
 oa,om,fa,fm,ca,cm=independently_derive(old,f)
 da,sz=decode(new,0x80037040);need(da==ca and newmaps[0]==cm,'Actual candidate differs from F-derived assets')
 need(read(new,0x8003703c,4)==b'bk01' and 0x80037040+sz<=0x80038144,'Atlas record bounds')
 return {'exe_bytes':len(new),'changed_exe_bytes':len(diff),'changed_table_words':changes,'changed_code_words':4,'font_bytes_equal':90112,'logical_maps_1_to_70_equal':70,'map_unique_records':69,'aliases':[[16,17],[63,69]],'unowned_changed_bytes':0,'preserved_tail_bytes':67,'candidate_exe_sha256':sha(new),'candidate_atlas_sha256':sha(ca),'candidate_map_sha256':sha(cm)},(oa,om,fa,fm,ca,cm),dict(zip(nt,ot))

def primitives(b):
 at=0;out=[]
 while at<len(b):
  need(at+16<=len(b),'Primitive header');f,c,p,n=struct.unpack_from('<4I',b,at);at+=16
  need(0<n<=64 and n%4==0 and at+n<=len(b),'Primitive size');out.append((f,c,p,b[at:at+n]));at+=n
 return out

def normalize(v,reloc,k=''):
 if isinstance(v,dict):return {a:normalize(b,reloc,a) for a,b in v.items()}
 if isinstance(v,list):return [normalize(a,reloc,k) for a in v]
 if k=='font' and v==0x80038148:return 0x80037fa4
 if k=='record' and v in reloc:return reloc[v]
 return v

def compare_events(be,ne,reloc):
 for es in (be,ne):need(all(x['seq']==i for i,x in enumerate(es,1)),'Event sequence')
 def canon(es):
  out=[]
  for raw in es:
   v=normalize(raw,reloc);v.pop('seq');k=v['kind']
   if k in {'observer_armed','native_map_verified','menu_capture'}:continue
   if k in {'atlas_native_postdecode','atlas_postdecode_passthrough','atlas_postdecode'}:
    v['kind']='atlas_postdecode'
    for key in ('changed_bytes','loader','pixelbase'):v.pop(key,None)
   if k=='target_map_postdecode':v.pop('changed_bytes',None)
   if k=='complete':v.pop('write_bytes')
   out.append(v)
  return out
 b,n=canon(be),canon(ne);need(len(b)==len(n),'Common event count');pc=[];selected=0
 for i,(a,c) in enumerate(zip(b,n)):
  if a['kind'] in KEY:selected+=1
  if a['kind'] in ASYNC and c['kind']==a['kind']:
   ap,cp=a.pop('pc'),c.pop('pc')
   if ap!=cp:pc.append({'index':i,'kind':a['kind'],'frame':a['frame'],'original_pc':hex(ap),'native_pc':hex(cp)})
  need(a==c,'Common event non-excluded field difference')
 return {'common_events':len(b),'selected_control_events':selected,'asynchronous_pc_differences':len(pc),'pc_difference_kinds':dict(collections.Counter(x['kind'] for x in pc)),'pc_difference_addresses':sorted(set(x[z] for x in pc for z in ('original_pc','native_pc'))),'controller_pc_differences':[x for x in pc if x['kind']=='controller'],'other_field_difference_count':0,'instruction_lockstep_proven':False}

def border(fa,fm):
 pal,tiles,_=atlas(fa);out=[]
 cells=mapcells(fm)
 for y in range(64):
  for x in range(320):
   if 8<=x<312 and 8<=y<56:continue
   c=cells[y//8*40+x//8];v=tiles[(c&4095)*32+(y%8)*4+x%8//2];ix=v>>4 if x%2==0 else v&15
   if ix:out.append((x,y,pal[(c>>12)*16+ix]&32767))
 return out

def capture_gate(b,n,meta,bpal,npal,expected):
 need(len(b)==len(n)==148480,'Capture shape');bp=struct.unpack('<74240H',b);np=struct.unpack('<74240H',n)
 need(len(bpal)==len(npal)==16384 and bpal[:0x12e0]==npal[:0x12e0] and bpal[0x1300:]==npal[0x1300:],'Palette outside bank7')
 colors={c&32767 for c in struct.unpack_from('<16H',bpal,0x1260) if c&32767}
 layers=meta['state']['layers'];active=[top for l,top in [(0,152),(1,8)] if layers[str(l)]['active']];text=faces=0
 for y in range(232):
  if not any(top<=y<top+64 for top in active):need(bp[y*320:(y+1)*320]==np[y*320:(y+1)*320],'Outside active frame pixel')
 for top in active:
  for x,y,c in expected:need(np[(top+y)*320+x]&32767==c,'F outer-border pixel')
  fy=top+12
  for y in range(fy,fy+40):need(bp[y*320+8:y*320+48]==np[y*320+8:y*320+48],'Portrait pixel');faces+=40
  for y in range(top+8,top+56):
   for x in range(48,312):
    p=y*320+x
    if bp[p]&32767 in colors or np[p]&32767 in colors:need(bp[p]==np[p],'Bidirectional bank3 text-color pixel');text+=1
 return {'borders':len(active),'border_pixels':len(active)*len(expected),'face_pixels':faces,'text_color_pixels':text}

def upload(ca):
 _,tiles,_=atlas(ca);out=bytearray(14336)
 for t in range(448):
  for y in range(8):
   for x in range(4):
    v=tiles[t*32+y*4+x];out[(t//32*8+y)*128+(t%32)*4+x]=(v>>4)|((v&15)<<4)
 return bytes(out)

def audit(root):
 native=root/'frames/native-prototype/private/native-01';base=root/'frames/runtime-prototype/private/baseline-02';ram=root/'frames/runtime-prototype/private/candidate-02';build=root/'frames/native-prototype/private/build-01';public=root/'frames/native-prototype/public'
 oldp=root/'private/inputs/ps1-extracted/boot.exe';fp=root/'private/f-ui-reference/extracted/boot.exe';recipep=root/'frames/repack-assessment/public/relocation_recipe.json'
 inputs=sorted(set([oldp,fp,recipep,build/'boot.exe',build/'build.json']+[p for d in (native,base,ram,public) for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts]))
 before={str(p.relative_to(root)):filehash(p) for p in inputs}
 manifest=jsonread(public/'SHA256SUMS.json')
 need(set(manifest)|{'SHA256SUMS.json'}=={p.name for p in public.iterdir() if p.is_file()},'Frozen producer file set')
 for name,value in manifest.items():need(filehash(public/name)==value,'Frozen producer checksum')
 need(filehash(recipep)=='42037e421e42f99cc07618cafab71dbea6297440516e4070a87ae758ce149a69','Fixed recipe identity')
 old,new,f=oldp.read_bytes(),(build/'boot.exe').read_bytes(),fp.read_bytes();recipe=jsonread(recipep)
 st,assets,reloc=static_gate(old,new,f,recipe);reloc[0x8004ea2b]=0x8004e922
 oa,om,fa,fm,ca,cm=assets;be,ne,ram_events=events(base),events(native),events(ram)
 comparison=compare_events(be,ne,reloc)
 nr=jsonread(native/'run.json')
 for field,value in {'returncode':0,'timed_out':False,'inputs_unchanged':True,'ram_injection':False,'pc_or_register_writes':0,'snapshot_restore':False,'external_executable':False,'emulator_launch_count':1}.items():need(nr[field]==value,'Native run '+field)
 need(nr['input_sha256']['observer']==filehash(public/'observe_native.lua') and nr['input_sha256']['runner']==filehash(public/'run_native.py'),'Executed source identity')
 need(nr['input_sha256']['exe']==sha(new),'Executed EXE identity')
 observer=(public/'observe_native.lua').read_text();runner=(public/'run_native.py').read_text()
 need("ffi.cast('const uint8_t*'" in observer and not re.search(r'regs\.(?:pc|GPR\.n\[[^]]+\])\s*=',observer),'Read-only observation register/memory source')
 need(not any(token in observer for token in ('writeU8','writeU16','writeU32','loadState','loadExe')),'Observer mutation API')
 need(all(flag in runner for flag in ("'-no-fastboot'","'-iso'","'-exec'","'-2mb'")),'Natural boot runner flags')
 need((native/'loaded-exe.payload').read_bytes()==new[2048:],'Natural whole-EXE payload')
 for name,expected in [('original_atlas.bin',oa),('candidate_atlas.bin',ca),('original_map.bin',om),('candidate_map.bin',cm),('atlas-natural-1.bin',ca),('atlas-natural-2.bin',ca),('atlas-upload-1672.bin',upload(ca)),('atlas-upload-5668.bin',upload(ca))]:need((native/name).read_bytes()==expected,'Saved natural asset '+name)
 last=ne[-1];need(last['kind']=='complete' and last['closed']==10202 and last['frame']==10322 and last['map_copies']==16 and last['atlas_loads']==2 and last['write_bytes']==0 and last['conflicts']==0,'Native completion')
 need(all(not any(e['state']['layers'][str(l)]['active'] for l in (0,1)) for e in ne if e['frame']>=10202 and 'state'in e),'Close tail reopened')
 need(not any(e['down'] for e in ne if e['kind']=='controller' and e['frame']>=10202),'Pressed after close')
 natural=[e for e in ne if e['kind']=='native_map_verified'];need(len(natural)==16 and all(e['record']==0x8004e148 and e['bytes']==656 and e['template'] in (4,5) for e in natural),'Natural target maps')
 need([e['frame'] for e in ne if e['kind']=='atlas_loader']==[1664,5660],'Atlas load frames')
 for layer,frame,top in [(0,8869,19),(1,8814,1)]:
  m=struct.unpack('<1120H',(native/f'map-{frame:06d}-layer{layer}.bin').read_bytes());need(m[top*40:(top+8)*40]==mapcells(cm) and not any(m[:top*40]+m[(top+8)*40:]),'Actual layer map copy')
 for label in ('initial','final'):
  memory=(native/(label+'.ram')).read_bytes();need(len(memory)==2097152,'RAM length');need(memory[0x38148:0x4e148]==read(old,0x80037fa4,90112),'Natural resident rawfont')
  for a,z in [(0x8006a324,0x8006a4b8),(0x80070700,0x800708a0),(0x800713b4,0x800715d8),(0x80071720,0x800718e4),(0x80086f94,0x80086f9c),(0x800a5e20,0x800a5e28)]:need(memory[a-0x80000000:z-0x80000000]==read(new,a,z-a),'Resident engine/code bytes')
 bp,np,rp=[primitives((d/'primitives.bin').read_bytes()) for d in (base,native,ram)];need(np==rp and len(np)==len(bp)==34760,'All native/RAM primitives')
 same=changed=fontprims=0
 for a,b in zip(bp,np):
  need(a[:3]==b[:3] and len(a[3])==len(b[3]),'Primitive schedule/address')
  if a[3]==b[3]:same+=1
  else:need(a[1]==0x800715d4 and a[3][:8]==b[3][:8] and a[3][12:]==b[3][12:] and struct.unpack_from('<H',b[3],10)[0]==0x7a47,'Non-frame primitive changed');changed+=1
  if len(a[3])>=12 and a[3][3]&252 in (0x64,0x74,0x7c) and struct.unpack_from('<H',a[3],10)[0]==0x7a43:need(a==b,'Font sprite');fontprims+=1
 expected=border(fa,fm);need(len(expected)==5882,'F reference count');names={p.stem for p in base.glob('capture-*.json')}|{'initial','final'}
 need(len(names)==119 and names=={p.stem for p in native.glob('capture-*.json')}|{'initial','final'} and names=={p.stem for p in ram.glob('capture-*.json')}|{'initial','final'},'Complete capture sets')
 totals=collections.Counter();hashes=[];testdata=None
 for stem in sorted(names):
  bm,nm,rm=[jsonread(d/(stem+'.json')) for d in (base,native,ram)]
  need(bm==rm==normalize(nm,reloc) and (nm['width'],nm['height'],nm['bpp'])==(320,232,0),'Capture metadata')
  b,n,r=[(d/(stem+'.pixels')).read_bytes() for d in (base,native,ram)];need(n==r,'Native/RAM capture pixel')
  bpal,npal=[(d/(stem+'.palette')).read_bytes() for d in (base,native)];v=capture_gate(b,n,bm,bpal,npal,expected);totals.update(v)
  bf,nf=[(d/(stem+'.font')).read_bytes() for d in (base,native)];need(len(bf)==len(nf)==8192 and bf==nf,'Raster buffer capture');totals['font_nonzero' if any(bf) else 'font_zero']+=1
  bu,nu=[(d/(stem+'.ui')).read_bytes() for d in (base,native)]
  need(len(bu)==len(nu)==8448,'UI shape')
  for layer in (0,1):
   for raw in (bu,nu):
    flags,gate=struct.unpack_from('<II',raw,layer*0xed4+0x1134);need(bool(flags&0x1000000)==bm['state']['layers'][str(layer)]['active'] and flags&65535==0 and gate&4==0,'Raw UI flags')
   for db in (0,1):
    o=layer*0xed4+0x5ec+db*20;need(bu[o+4:o+20]==nu[o+4:o+20],'Portrait primitive')
  if v['borders']==2 and testdata is None:testdata=(b,n,bm,bpal,npal,expected)
  hashes.append({'frame':nm['frame'],'sha256':sha(n)})
 need(totals['borders']==182 and totals['border_pixels']==1070524 and totals['text_color_pixels']==182005 and fontprims==5348,'Expected complete coverage')
 negatives=negative_controls(old,new,f,recipe,be,ne,reloc,np,testdata)
 menus=[]
 for frame in (4800,5355,5390):
  m=jsonread(native/f'menu-{frame}.json');pixels=(native/f'menu-{frame}.pixels').read_bytes();need(len(pixels)==148480 and m['frame']==frame,'Menu shape');menus.append({'frame':frame,'sha256':sha(pixels)})
 startup=primitives((native/'startup-primitives.bin').read_bytes());menuprim=sum(4800<=p[0]<=5390 for p in startup)
 after={str(p.relative_to(root)):filehash(p) for p in inputs};need(before==after,'Input changed during audit')
 return {'result':'PASS_WITH_BOUNDED_EVIDENCE_LIMITS','scope':'One existing frames-only private native build and saved cold boot. No game run by audit.','static':st,'execution':{'natural_whole_exe_bytes':1228800,'atlas_natural_decodes':2,'atlas_natural_uploads':2,'target_map_natural_decodes':16,'other_map_decodes_observed':0,'close':10202,'final':10322,'tail_vsync':120,'portrait_calls':last['portrait_calls'],'runtime_ram_writes':0,'external_executable':False,'snapshot_restore':False,'pc_gpr_writes':0,'launches':1},'events':comparison,'primitives':{'count':len(np),'all_identical_to_ram_reference':True,'identical_to_original':same,'frame_uv_clut_changed':changed,'unchanged_bank3_font_sprites':fontprims},'captures':{'pairs':len(names),'native_ram_full_screen_compared_pixels':len(names)*74240,'native_ram_difference_pixels':0,**dict(totals),'border_differences':0,'portrait_differences':0,'outside_frame_differences':0,'text_color_differences':0,'non_bank7_palette_differences':0,'capture_hashes':hashes},'negative_controls':negatives,'menu':{'candidate_only_captures':menus,'startup_primitive_count':len(startup),'menu_window_primitive_count':menuprim,'original_matched_visual_comparison':False},'input_integrity':{'files':len(inputs),'unchanged':True,'manifest_sha256':sha(json.dumps(before,sort_keys=True).encode()),'producer_public_sources':{p.name:filehash(p) for p in public.glob('*') if p.suffix in ('.py','.lua')}},'limits':['One cold-boot scene; not original hardware, all scenes, all consumers, or opening-native integration.','Resource0 and bank7 change globally from first boot; menu visual equivalence is not established.','No instruction lockstep: 685 asynchronous PC samples differ, including 8 selected controller samples. Exact named relocations and observer-only fields are explicitly normalized.','Font raster buffers include 62 all-zero and 57 nonzero samples; equality of a zero buffer does not alone prove rendered text. Bank3-colored text-region pixels, rawfont, and bank3 sprite packets were checked separately.','Text-region test is a bidirectional bank3-color classification, not OCR or an exhaustive glyph-label attribution.','Saved observation source and artifacts are audited; no new independent live execution was performed. Known hooked paths do not prove all raw DMA/GPU writers observed.']}

def negative_controls(old,new,f,r,be,ne,reloc,prims,data):
 results={}
 def reject(name,cb):
  try:cb()
  except (ValueError,KeyError,struct.error):results[name]='rejected'
  else:raise ValueError('Negative control accepted: '+name)
 for name,address in [('unowned_exe_byte',0x800506ef),('one_map_pointer',0x80036ea8),('font_pointer',0x80038144),('wrong_signed_carry',0x80086f94),('rawfont_byte',0x80038148),('one_nonzero_map_payload',0x8004e1a7)]:
  bad=bytearray(new);bad[address-DELTA]^=1;reject(name,lambda bad=bad:static_gate(old,bytes(bad),f,r))
 bad=bytearray(new);struct.pack_into('<I',bad,0x80086f94-DELTA,0x3c038003);altered=copy.deepcopy(r);altered['font_code_word_updates'][0]['new_word']='0x3c038003'
 reject('signed_carry_with_recipe_also_mutated',lambda:static_gate(old,bytes(bad),f,altered))
 # Ownership is checked independently of recipe hash, so hash updates cannot whitelist owner escape.
 bad=bytearray(new);bad[0x800506ef-DELTA]^=1;reject('owner_escape_even_with_unchanged_pool_hash',lambda:static_gate(old,bytes(bad),f,r))
 for kind,key in [('controller','down'),('vm_fetch','opcode'),('sound_enqueue','a0'),('state_change','frame'),('resource_resolved','record')]:
  bad=copy.deepcopy(ne);v=next(x for x in bad if x['kind']==kind);v[key]=int(v[key])^1;reject('event_'+kind,lambda bad=bad:compare_events(be,bad,reloc))
 bad=copy.deepcopy(ne);next(x for x in bad if x['kind']=='vm_return')['pc']^=4;reject('non_vsync_pc',lambda:compare_events(be,bad,reloc))
 bad=copy.deepcopy(ne);bad[-1]['frame']-=1;reject('close_tail_119',lambda:compare_events(be,bad,reloc))
 b,n,m,bp,np,expected=data
 for name,pos in [('outside_pixel',0),('portrait_pixel',(20*320+8)*2),('border_pixel',((expected[0][1]+8)*320+expected[0][0])*2)]:
  bad=bytearray(n);bad[pos]^=1;reject(name,lambda bad=bad:capture_gate(b,bytes(bad),m,bp,np,expected))
 bad=bytearray(n);bad[((expected[0][1]+8)*320+expected[0][0])*2]^=1
 reject('one_good_118_bad_captures',lambda:[capture_gate(b,x,m,bp,np,expected) for x in [n]+[bytes(bad)]*118])
 bad=bytearray(np);bad[0x12df]^=1;reject('palette_outside_bank7',lambda:capture_gate(b,n,m,bp,bytes(bad),expected))
 need(prims,'Primitive fixture');bad=list(prims);q=list(bad[0]);q[2]^=4;bad[0]=tuple(q);reject('one_primitive_pointer',lambda:need(prims==bad,'Primitive equality'))
 reject('truncated_primitive',lambda:primitives(bytes(15)))
 words=struct.unpack('<74240H',n);colors={v&32767 for v in struct.unpack_from('<16H',bp,0x1260) if v&32767};pos=next(y*320+x for y in range(16,64) for x in range(48,312) if words[y*320+x]&32767 in colors)
 bad=bytearray(n);bad[pos*2]^=1;reject('one_text_color_pixel',lambda:capture_gate(b,bytes(bad),m,bp,np,expected))
 return results

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[3]);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=audit(a.root)
 with a.output.open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')
 print('PASS: fixed native candidate independently audited')
