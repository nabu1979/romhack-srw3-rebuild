#!/usr/bin/env python3
"""Restore approved Google SDK/NDK packages into a fresh private directory.
Run only after explicit SDK license approval; this script does not accept licenses.
No OS installation, package scripts, device connection or registration.
"""
import argparse, hashlib, json, os, stat, urllib.request, zipfile
from pathlib import Path, PurePosixPath
PACKAGES=[
 ('ndk/30.0.16248370','android-ndk-r30-linux.zip',738633529,'5107f898313790e449e87eee2183d9a20602dee9','android-ndk-r30'),
 ('platforms/android-35','platform-35_r02.zip',64273788,'0bb560a90a7a2cbd0dd8348224d518b638fe7949','android-35'),
 ('build-tools/35.0.0','build-tools_r35_linux.zip',61958799,'2cfaa0bbb2336e9ec18ed3ecea84fa2e2af607bc','android-15'),
 ('platform-tools','platform-tools_r37.0.1-linux.zip',9054187,'477254aa5f903c15cf51001717bdf347fb6b53e0','platform-tools'),
]
def digest(p,kind):
 with open(p,'rb') as f:return hashlib.file_digest(f,kind).hexdigest()
def fetch(url,dst,size,checksum):
 if dst.exists():
  if dst.stat().st_size!=size or digest(dst,'sha1')!=checksum: raise RuntimeError('Existing archive mismatch')
  return
 part=dst.with_suffix(dst.suffix+'.partial')
 if part.exists(): raise RuntimeError('Prior incomplete download needs explicit inspection')
 with urllib.request.urlopen(url,timeout=60) as r,open(part,'xb') as f:
  total=0
  while b:=r.read(1024*1024):
   total+=len(b)
   if total>size: raise RuntimeError('Oversize archive')
   f.write(b)
  f.flush();os.fsync(f.fileno())
 if part.stat().st_size!=size or digest(part,'sha1')!=checksum: raise RuntimeError('Official archive hash mismatch')
 part.rename(dst)
def extract(src,dst,top):
 if dst.exists(): raise RuntimeError('Destination already exists; do not overwrite tooling')
 dst.mkdir(parents=True)
 with zipfile.ZipFile(src) as z:
  for i in z.infolist():
   p=PurePosixPath(i.filename)
   if p.is_absolute() or '..' in p.parts or not p.parts or p.parts[0]!=top: raise RuntimeError('Unexpected archive root/path')
   if len(p.parts)==1: continue
   target=dst.joinpath(*p.parts[1:]);target.parent.mkdir(parents=True,exist_ok=True)
   if not target.resolve().is_relative_to(dst.resolve()): raise RuntimeError('Archive escape')
   mode=i.external_attr>>16
   if i.is_dir(): target.mkdir(exist_ok=True)
   elif stat.S_ISLNK(mode):
    link=z.read(i).decode(); resolved=(target.parent/link).resolve()
    if os.path.isabs(link) or not resolved.is_relative_to(dst.resolve()): raise RuntimeError('Symlink escape')
    target.symlink_to(link)
   else:
    with z.open(i) as r,open(target,'xb') as f:
     while b:=r.read(1024*1024):f.write(b)
    target.chmod(mode&0o777 or 0o644)
  if z.testzip():raise RuntimeError('Archive CRC error')
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--approved-license-record',type=Path,required=True);a=p.parse_args()
 if not a.approved_license_record.is_file(): raise RuntimeError('Explicit authorization record required; no automatic agreement')
 root=a.root.resolve();root.mkdir(parents=True,exist_ok=True); cache=root/'archives';cache.mkdir(exist_ok=True)
 receipt=[]
 for dest,name,size,sha1,top in PACKAGES:
  url='https://dl.google.com/android/repository/'+name;archive=cache/name
  print('fetch',name,flush=True);fetch(url,archive,size,sha1)
  print('extract',name,flush=True);extract(archive,root/'sdk'/dest,top)
  receipt.append({'package':dest,'url':url,'bytes':size,'official_sha1':sha1,'sha256':digest(archive,'sha256')})
  (root/'TOOLING_PARTIAL.json').write_text(json.dumps(receipt,indent=2)+'\n')
 (root/'TOOLING.json').write_text(json.dumps({'status':'restored','packages':receipt},indent=2)+'\n')
if __name__=='__main__':main()
