# SPDX-License-Identifier: MIT
"""Download hash-pinned official Debian packages; extract only into private roots.
No installation scripts, dpkg registration, sudo, host configuration or guest run.
"""
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess
BASE=Path(__file__).resolve().parents[2]
for group in ['toolchain','target']:
 manifest=json.loads((BASE/'public/arm-abi-plan'/f'bullseye-{group}-packages.json').read_text())
 cache=BASE/'debs'/f'bullseye-{group}';cache.mkdir(exist_ok=True)
 root=BASE/'private'/f'bullseye-{group}-root';root.mkdir(exist_ok=True)
 def fetch(p):
  if not p['url'].startswith(('https://deb.debian.org/debian/','https://deb.debian.org/debian-security/','https://security.debian.org/debian-security/')):raise ValueError('Nonofficial package URL')
  actual_url=p['url'].replace('https://deb.debian.org/debian-security/','https://archive.debian.org/debian-security/')
  p=dict(p,actual_download_url=actual_url)
  path=cache/Path(p['filename']).name
  if not path.exists():
   tmp=path.with_suffix('.part');subprocess.run(['curl','-fsSL','--retry','2','--max-time','120',actual_url,'-o',str(tmp)],check=True)
   if tmp.stat().st_size!=p['size_bytes'] or hashlib.sha256(tmp.read_bytes()).hexdigest()!=p['sha256']:raise ValueError('Downloaded package mismatch '+p['name'])
   tmp.rename(path)
  if path.stat().st_size!=p['size_bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=p['sha256']:raise ValueError('Cached package mismatch '+p['name'])
  print(json.dumps({'group':group,'verified':p['name'],'version':p['version']}),flush=True)
  return p,path
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
  verified=list(executor.map(fetch,manifest['packages']))
 for p,path in verified:
  subprocess.run(['dpkg-deb','-x',str(path),str(root)],check=True)
 receipt={'group':group,'packages':[{k:p[k] for k in ['name','version','architecture','sha256','url','actual_download_url']} for p,_ in verified],'extracted':True,'package_scripts_executed':False,'host_installation':False}
 (BASE/'public/arm-abi-plan'/f'bullseye-{group}-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({'group':group,'extracted_count':len(verified)}),flush=True)

