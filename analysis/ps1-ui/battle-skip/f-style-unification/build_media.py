# SPDX-License-Identifier: MIT
"""Same-extent v1.1 Track 1 overlay; Track 2 and every unrelated sector unchanged."""
import argparse,hashlib,json,os,struct,sys
from pathlib import Path
import build_component as c
T1_SHA='199c5d490fb4d7a109ed90e10442c9cb66baab6892dcc6d484c6716bca1f8da8'
T2_SHA='2fbf5a94ffc8b475741529c4a95d580c937ca37db31db227e0d6c7a917a1e95f'
RAW,DATA=2352,2048

def build(track1,track2,files,component,out):
 track1,track2,files,component,out=map(Path,(track1,track2,files,component,out))
 c.need('private' in out.resolve().parts and not out.exists(),'Fresh private output')
 p=c.module(c.UI/'opening-telop/native-disc-patch/patch_disc.py','fstyle_sectors');sys.modules['patch_disc']=p
 ref=c.module(c.UI/'opening-telop/native-disc-patch/test_patch_disc.py','fstyle_reference')
 # Read-only inventory walker from the adopted v1.1 recipe.
 olddir=c.UI/'episode-title/index-cache-repeat';s=c.module(olddir/'build_media.py','fstyle_inventory')
 with track1.open('rb') as source,track2.open('rb') as audio:
  c.need(p.hash_stream(source)==T1_SHA and p.hash_stream(audio)==T2_SHA,'Accepted v1.1 tracks')
  c.need(track1.stat().st_size==547086960 and track2.stat().st_size==32104800,'Track extents')
  entries=s.inventory(source,p);c.need(len(entries)==27,'Accepted ISO entry count')
  for name in c.PINS:
   r=entries[name];c.need(p.payload(source,r['lba'],r['size'])==(files/name).read_bytes(),'Embedded accepted '+name)
  changes={};beforemap={}
  for name in ('SKIP.BIN','SRW3MOD.EXE'):
   data=(component/name).read_bytes();r=entries[name]
   c.need(len(data)==r['size'],'Same-size component '+name)
   for i in range((len(data)+DATA-1)//DATA):
    lba=r['lba']+i;body=data[i*DATA:(i+1)*DATA].ljust(DATA,b'\0')
    before=p.read_sector(source,lba)
    if before[24:2072]==body:continue
    p.validate_sector(before,lba);new=bytearray(before);new[24:2072]=body;new=p.regenerated(new)
    c.need(new==ref.reference_sector(lba,body,before[18]),'Independent EDC/ECC')
    p.validate_sector(new,lba);changes[lba]=new;beforemap[lba]=before
  c.need(changes,'Meaningful candidate')
  out.mkdir(parents=True);one=out/'SRW3_MOD_v1.2 (Track 1).bin';two=out/'SRW3_MOD_v1.2 (Track 2).bin'
  source.seek(0)
  with one.open('xb') as target:
   for lba in range(track1.stat().st_size//RAW):
    data=source.read(RAW);c.need(len(data)==RAW,'Complete source sector');target.write(changes.get(lba,data))
  # Audio is a byte-for-byte copied file, not a link that could alias future edits.
  audio.seek(0)
  with two.open('xb') as target:
   while data:=audio.read(1024*1024):target.write(data)
  cue='FILE "'+one.name+'" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\nFILE "'+two.name+'" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n'
  (out/'SRW3_MOD_v1.2.cue').write_text(cue)
  with one.open('rb') as target:
   source.seek(0);inverse=hashlib.sha256();diff=[]
   for lba in range(track1.stat().st_size//RAW):
    before,after=source.read(RAW),target.read(RAW)
    c.need(len(after)==RAW,'Full output readback')
    if before!=after:c.need(after==changes.get(lba),'Exact sector allowlist');diff.append(lba)
    inverse.update(beforemap.get(lba,after))
   c.need(diff==sorted(changes) and inverse.hexdigest()==T1_SHA,'Exact inverse restoration')
   c.need(s.inventory(target,p)==entries,'All ISO directory entries unchanged')
   for name in ('SKIP.BIN','SRW3MOD.EXE'):
    r=entries[name];c.need(p.payload(target,r['lba'],r['size'])==(component/name).read_bytes(),'Embedded candidate '+name)
   t1_sha=p.hash_stream(target)
  with two.open('rb') as f:c.need(p.hash_stream(f)==T2_SHA,'Audio full readback')
  c.need(p.hash_stream(source)==T1_SHA and p.hash_stream(audio)==T2_SHA,'Original tracks unchanged')
 report=dict(schema='srw3-f-style-media-v1',candidate='SRW3_MOD_v1.2',track1_sha256=t1_sha,track2_sha256=T2_SHA,
  accepted_track1_sha256=T1_SHA,changed_sectors=sorted(changes),inverse_restoration_sha256=inverse.hexdigest(),
  exact_iso_entries_preserved=True,original_boot_unchanged=True,track_geometry_unchanged=True,
  independent_edc_ecc=True,game_runtime_verified=False,component=json.loads((component/'BUILD.json').read_text()))
 (out/'MEDIA.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('track1','track2','files','component','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();print(json.dumps(build(a.track1,a.track2,a.files,a.component,a.out),indent=2))
