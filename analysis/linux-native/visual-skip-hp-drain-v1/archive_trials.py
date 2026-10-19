#!/usr/bin/env python3
"""Privately preserve completed temporary trial artifacts; delete nothing."""
from pathlib import Path
import hashlib,json,tarfile
from trial_checks import check
H=Path(__file__).resolve().parent;R=H.parents[1]
NAMES=['srw-hp-drain-normal001','srw-hp-drain-square-off001','srw-hp-drain-square-on001']
ARC=R/'private/visual-skip-hp-drain-trials-v1.tar.gz';DEST=Path('/tmp/srw-hp-drain-trials-verified-restore')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
req(not ARC.exists()and not DEST.exists(),'fresh archive and restore required')
files={}
for name in NAMES:
 d=Path('/tmp')/name;req(d==d.resolve(),'canonical temporary trial');r=json.loads((d/'result.json').read_text());check('square_on' if 'square-on' in name else 'square_off' if 'square-off' in name else 'normal',r)
 for p in sorted(d.rglob('*')):
  req(not p.is_symlink(),'symlink not admitted')
  if p.is_file():files[str(p.relative_to('/tmp'))]=sha(p)
  else:req(p.is_dir(),'regular files/directories only')
with tarfile.open(ARC,'w:gz',compresslevel=6)as t:
 for n in files:t.add(Path('/tmp')/n,arcname=n,recursive=False)
DEST.mkdir()
with tarfile.open(ARC,'r:gz')as t:
 ms=t.getmembers();req(len(ms)==len(files)and {m.name for m in ms}==set(files),'exact archive inventory')
 for m in ms:
  req(m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts,'safe regular member')
  p=DEST/m.name;p.parent.mkdir(parents=True,exist_ok=True)
  with t.extractfile(m)as f,p.open('wb')as out:
   for b in iter(lambda:f.read(1024*1024),b''):out.write(b)
  req(sha(p)==files[m.name],'actual restore differs')
for n,h in files.items():req(sha(Path('/tmp')/n)==h,'original temporary trial changed')
m={'schema':'srw-hp-drain-private-trials-archive-v1','archive_sha256':sha(ARC),'archive_size':ARC.stat().st_size,'files':files,'all_actual_restored_hashes_match':True,'all_original_trial_files_unchanged':True,'no_deletion':True,'partial_on_trial_preserved_with_original_success_false':True,'planned_two_side_application_not_achieved':True}
(ARC.parent/(ARC.name+'.manifest.json')).write_text(json.dumps(m,indent=2)+'\n')
public={k:v for k,v in m.items()if k!='files'};public.update(file_count=len(files),archive_name=ARC.name,private_artifacts_only=True)
(H/'trials-archive-validation.json').write_text(json.dumps(public,indent=2)+'\n');print(json.dumps(public))
