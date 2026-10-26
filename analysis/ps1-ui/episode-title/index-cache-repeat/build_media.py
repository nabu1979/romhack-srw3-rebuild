# SPDX-License-Identifier: MIT
"""Fresh same-extent overlay of the accepted CHD's verified raw BIN.

Only index component/core wrapper, root filename, and SYSTEM.CNF change.
Does not touch baseline, invoke an emulator, upload, or create CHD by itself.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import build_component as c

BIN_SHA='400bddc39cb958874254bf0afbf4c3b6a351f2f08069d344c123daea2c08e718'
RAW,DATA=2352,2048
BIN_NAME='SRW3_MOD_v1.1.bin'
CUE_NAME='SRW3_MOD_v1.1.cue'

def dependencies():
 path=c.UI/'opening-telop/native-disc-patch'
 p=c.module(path/'patch_disc.py','repeat_sector_math');sys.modules['patch_disc']=p
 r=c.module(path/'test_patch_disc.py','repeat_sector_reference')
 return p,r

def inventory(f,p):
 pvd=p.payload(f,16,DATA);c.need(pvd[:7]==b'\1CD001\1','ISO PVD')
 c.need(p.both(pvd,80,4)*RAW==p.IMAGE_SIZE and p.both(pvd,128,2)==DATA,'Original geometry')
 root=p.record(pvd[156:156+pvd[156]]);c.need((root['lba'],root['size'])==(22,DATA),'Root extent')
 entries={};seen=set()
 def walk(row,prefix):
  key=(row['lba'],row['size']);c.need(key not in seen and len(seen)<32,'No directory alias')
  seen.add(key)
  for r in p.directory_records(p.payload(f,*key)):
   if r['id'] in (b'\0',b'\1'):continue
   name=r['id'].decode('ascii');name=name if r['directory'] else name.removesuffix(';1')
   c.need(prefix+name not in entries,'Unique ISO entry');entries[prefix+name]=r
   if r['directory']:walk(r,prefix+name+'/')
 walk(root,'');return entries

def edit_system(data):
 old=b'BOOT=cdrom:\\WRAP.EXE;1';new=b'BOOT=cdrom:\\'+c.BOOT_NAME.encode()+b';1'
 c.need(data.count(old)==1 and data.startswith(old+b'\r\n'),'Exact retained BOOT directive')
 out=data.replace(old,new,1)
 c.need(out.startswith(new+b'\r\n') and b'WRAP.EXE' not in out,'SRW3-only internal boot name')
 return out

def edit_root(data,system_size,p):
 c.need(len(data)==DATA,'One root sector');out=bytearray();pos=0;renamed=system=0
 while pos<len(data) and data[pos]:
  size=data[pos];raw=data[pos:pos+size];row=p.record(raw);new=bytearray(raw)
  if row['id']==b'WRAP.EXE;1':
   name=c.BOOT_NAME.encode()+b';1';new=bytearray(raw[:33])+name
   if len(new)%2:new.append(0)
   new[0]=len(new);new[32]=len(name);renamed+=1
   c.need(p.record(new)==dict(row,id=name),'Only wrapper identifier changes')
  if row['id']==b'SYSTEM.CNF;1':
   new[10:18]=struct.pack('<I',system_size)+struct.pack('>I',system_size);system+=1
  out.extend(new);pos+=size
 c.need(not any(data[pos:]) and renamed==system==1 and len(out)<=DATA,'Exact two directory updates')
 result=bytes(out).ljust(DATA,b'\0');p.directory_records(result);return result

def build(image,cue,files,out):
 image,cue,files,out=map(Path,(image,cue,files,out))
 c.need('private' in out.resolve().parts and not out.exists(),'Fresh private output directory')
 p,ref=dependencies();component_report=c.build(files)
 blobs,old,pairs,_=c.authenticate(files)
 g=c.n.emit(pairs,root_target=c.ROOT_TARGET,init_target=c.INIT_TARGET,header_frame_delta=c.FRAME_DELTA)
 core=bytearray(blobs['SKIP.BIN']);off=c.n.BASE-0x80200000;core[off:off+len(g['code'])]=g['code']
 patches=[(pc,pre,0x08000000|(g['labels']['root']>>2&0x3FFFFFF) if pc==0x80069850 else new) for pc,pre,new in old['patches']]
 for pc,name,delay in [(0x80058DFC,'async',0x8C700000),(0x80059044,'sync',0x8C680000),
                      (0x800589BC,'header',0),(0x80069D30,'scope',0x90430000)]:
  patches.extend([(pc,c.word(blobs['SLPS_025.30'],pc),0x08000000|(g['labels'][name]>>2&0x3FFFFFF)),
                  (pc+4,c.word(blobs['SLPS_025.30'],pc+4),delay)])
 l=c.loader();contract=l.make_contract(blobs['SLPS_025.30'],c.PINS['SLPS_025.30'],bytes(core),patches,0x80200000,0x80210000,g['labels']['init'])
 wrapper=l.generate(contract,target_name='SLPS_025.30;1')['exe']
 c.need(c.sha(wrapper)==component_report['wrapper_sha256'] and c.sha(core)==component_report['core_sha256'],'One component identity')
 cue_data=cue.read_bytes();expected=(b'FILE "'+image.name.encode()+b'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n  TRACK 02 AUDIO\n    INDEX 00 51:41:30\n    INDEX 01 51:43:30\n')
 c.need(cue_data==expected,'Exact retained track geometry')
 newcue=cue_data.replace(image.name.encode(),BIN_NAME.encode(),1)
 with image.open('rb') as source:
  c.need(image.stat().st_size==p.IMAGE_SIZE and p.hash_stream(source)==BIN_SHA,'Accepted original BIN hash')
  entries=inventory(source,p);c.need(len(entries)==27,'Accepted entry count')
  for name in ('SLPS_025.30','WRAP.EXE','SKIP.BIN'):
   row=entries[name];c.need(p.payload(source,row['lba'],row['size'])==blobs[name],'Embedded accepted '+name)
  oldsys=p.payload(source,entries['SYSTEM.CNF']['lba'],entries['SYSTEM.CNF']['size'])
  system=edit_system(oldsys)
  payloads={22:edit_root(p.payload(source,22,DATA),len(system),p)}
  updates={'WRAP.EXE':wrapper,'SKIP.BIN':bytes(core),'SYSTEM.CNF':system}
  for name,data in updates.items():
   row=entries[name];c.need((len(data)+DATA-1)//DATA==(row['size']+DATA-1)//DATA,'No extent growth')
   for i in range((len(data)+DATA-1)//DATA):
    lba=row['lba']+i;before=p.payload(source,lba,DATA)
    body=data[i*DATA:(i+1)*DATA]
    # Require old filesystem tail empty before changing size or padding.
    if name=='SYSTEM.CNF':c.need(not any(before[len(oldsys):]),'SYSTEM padding empty')
    after=body.ljust(DATA,b'\0')
    if after!=before:payloads[lba]=after
  changed={};rollback={}
  for lba,data in payloads.items():
   before=p.read_sector(source,lba);p.validate_sector(before,lba)
   new=bytearray(before);new[24:2072]=data;new=p.regenerated(new)
   c.need(new==ref.reference_sector(lba,data,before[18]),'Independent EDC/P/Q')
   p.validate_sector(new,lba);c.need(new!=before,'Nonempty planned sector change')
   changed[lba]=new;rollback[lba]=before
  out.mkdir(parents=True)
  source.seek(0);target=out/BIN_NAME
  with target.open('xb') as f:
   for lba in range(p.IMAGE_SIZE//RAW):
    before=source.read(RAW);c.need(len(before)==RAW,'Full source read');f.write(changed.get(lba,before))
   f.flush();os.fsync(f.fileno())
  (out/CUE_NAME).write_bytes(newcue)
  with target.open('rb') as f:
   source.seek(0);inverse=hashlib.sha256();diff=[]
   for lba in range(p.IMAGE_SIZE//RAW):
    before,after=source.read(RAW),f.read(RAW);c.need(len(after)==RAW,'Full output readback')
    if before!=after:c.need(after==changed.get(lba),'Exact sector allowlist');diff.append(lba)
    inverse.update(rollback.get(lba,after))
   c.need(diff==sorted(changed) and inverse.hexdigest()==BIN_SHA,'Exact inverse restoration')
   post=inventory(f,p);expected=dict(entries)
   expected[c.BOOT_NAME]=dict(expected.pop('WRAP.EXE'),id=c.BOOT_NAME.encode()+b';1')
   expected['SYSTEM.CNF']=dict(expected['SYSTEM.CNF'],size=len(system))
   c.need(post==expected and 'WRAP.EXE' not in post,'Exact renamed ISO inventory')
   for name,data in [(c.BOOT_NAME,wrapper),('SKIP.BIN',bytes(core)),('SYSTEM.CNF',system),('SLPS_025.30',blobs['SLPS_025.30'])]:
    row=post[name];c.need(p.payload(f,row['lba'],row['size'])==data,'Embedded candidate '+name)
   candidate_sha=p.hash_stream(f)
  c.need(p.hash_stream(source)==BIN_SHA and cue.read_bytes()==cue_data,'Source media preserved')
 report=dict(schema='srw3-map-index-repeat-media-v1',component=component_report,
  accepted_bin_sha256=BIN_SHA,candidate_bin_sha256=candidate_sha,
  changed_sectors=sorted(changed),inverse_restoration_sha256=inverse.hexdigest(),
  unchanged_asset_bytes_and_extents=True,original_BOOT_bytes_unchanged=True,
  system_boot=c.BOOT_NAME+';1',iso_boot=c.BOOT_NAME+';1',old_wrapper_name_absent=True,
  chd_output_name=c.CHD_NAME,track_geometry_unchanged=True,independent_edc_ecc=True,
  game_runtime_verified=False,elapsed_time_measured=False)
 (out/'MEDIA.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'contract.json').write_text(json.dumps(contract,indent=2)+'\n')
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--image',type=Path,required=True);p.add_argument('--cue',type=Path,required=True)
 p.add_argument('--files',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();print(json.dumps(build(a.image,a.cue,a.files,a.out),indent=2))
