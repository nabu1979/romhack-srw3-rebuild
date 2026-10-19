#!/usr/bin/env python3
"""Retain the new temporary build as a private verified archive; delete nothing."""
from pathlib import Path
import argparse,hashlib,json,os,tarfile
H=Path(__file__).resolve().parent;R=H.parents[1]
def sha(p):
 d=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):d.update(b)
 return d.hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--build',type=Path,required=True);ap.add_argument('--archive',type=Path,required=True);ap.add_argument('--restore',type=Path,required=True);a=ap.parse_args();src=a.build.absolute();arc=a.archive.absolute();dest=a.restore.absolute()
 req(src==src.resolve() and src.parent==Path('/tmp') and src.name.startswith('srw-voice-palette-') and src.is_dir(),'temporary owned build')
 req(arc==arc.resolve() and R/'private' in arc.parents and not arc.exists(),'fresh private archive')
 req(dest==dest.resolve() and dest.parent==Path('/tmp') and dest.name.startswith('srw-voice-palette-') and not dest.exists() and dest!=src,'fresh temporary restore')
 files={}
 for p in sorted(src.rglob('*')):
  req(not p.is_symlink(),'no symlink in build archive')
  if p.is_file():files[str(p.relative_to(src))]=sha(p)
  else:req(p.is_dir(),'regular files/directories only')
 req(files and 'SRW3_UI_Native_Prototype' in files and 'build-validation.json' in files,'completed build required')
 build=json.loads((src/'build-validation.json').read_text());req(build['binary_sha256']==files['SRW3_UI_Native_Prototype'],'binary identity')
 with tarfile.open(arc,'w:gz',compresslevel=6) as t:
  for n in files:t.add(src/n,arcname=n,recursive=False)
 dest.mkdir()
 with tarfile.open(arc,'r:gz') as t:
  members=t.getmembers();req(len(members)==len(files) and {m.name for m in members}==set(files),'archive inventory exact')
  for m in members:
   req(m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'safe regular member')
   out=dest/m.name;out.parent.mkdir(parents=True,exist_ok=True)
   with t.extractfile(m) as f,out.open('wb') as g:
    for b in iter(lambda:f.read(1024*1024),b''):g.write(b)
   out.chmod(m.mode&0o777);req(sha(out)==files[m.name],'actual restored bytes differ')
 for n,h in files.items():req(sha(src/n)==h,'temporary source changed during archive')
 inventory={'schema':'srw-voice-palette-private-build-archive-v1','files':files,'archive_sha256':sha(arc),'archive_size':arc.stat().st_size,'source_directory':str(src),'verified_restore_directory':str(dest),'all_restored_hashes_match':True,'all_original_temporary_files_unchanged':True,'no_deletion':True}
 (arc.parent/(arc.name+'.manifest.json')).write_text(json.dumps(inventory,indent=2)+'\n')
 public={'schema':inventory['schema'],'archive_name':arc.name,'archive_sha256':inventory['archive_sha256'],'archive_size':inventory['archive_size'],'file_count':len(files),'binary_sha256':files['SRW3_UI_Native_Prototype'],'all_restored_hashes_match':True,'all_original_temporary_files_unchanged':True,'no_deletion':True,'archive_is_private_and_contains_binary_data':True}
 (H/'archive-validation.json').write_text(json.dumps(public,indent=2)+'\n');print(json.dumps(public),flush=True)
if __name__=='__main__':main()
