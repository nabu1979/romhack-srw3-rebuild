if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
import concurrent.futures,hashlib,json,subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
packages=json.loads((base/'selected-packages.json').read_text())
(base/'debs').mkdir(exist_ok=True);(base/'sysroot').mkdir(exist_ok=True)
def fetch(p):
 dest=base/'debs'/Path(p['Filename']).name
 if not dest.exists(): subprocess.run(['curl','--fail','--location','--silent','--show-error','--max-time','180','https://deb.debian.org/debian/'+p['Filename'],'-o',str(dest)],check=True)
 assert hashlib.sha256(dest.read_bytes()).hexdigest()==p['SHA256'], p['Package']
 print('VERIFIED',p['Package'],p['Version'],flush=True)
 return dest
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e: files=list(e.map(fetch,packages))
for file in files: subprocess.run(['dpkg-deb','--extract',str(file),str(base/'sysroot')],check=True)
print('EXTRACTED',len(files),'packages, no installation or maintainer scripts')
