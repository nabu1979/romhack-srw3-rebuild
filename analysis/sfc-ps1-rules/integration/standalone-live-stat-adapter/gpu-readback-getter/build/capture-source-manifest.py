if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
from pathlib import Path
import subprocess,json,hashlib
root=Path(__file__).resolve().parent
for name in ['upstream','getter-source']:
 base=root/name; allfiles=[];repos=[base]
 for line in subprocess.check_output(['git','-C',str(base),'submodule','status','--recursive'],text=True).splitlines():
  if line[0]==' ': repos.append(base/line[1:].split()[1])
  elif line[0]=='+': raise RuntimeError('Mismatching pin '+line)
 for repo in repos:
  for f in subprocess.check_output(['git','-C',str(repo),'ls-files','-z']).decode().split('\0'):
   if not f:continue
   p=repo/f
   if p.is_file(): allfiles.append({'path':str(p.relative_to(base)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 out=root/'source-provenance'/f'{name}-tracked-sha256.json';out.write_text(json.dumps(allfiles,indent=2)+'\n')
 print(name,len(allfiles),'files',hashlib.sha256(out.read_bytes()).hexdigest())
