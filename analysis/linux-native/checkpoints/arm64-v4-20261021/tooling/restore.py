"""Restore approved pinned Debian tools into this private directory only."""
from pathlib import Path
import json,hashlib,subprocess,lzma,concurrent.futures,os
B=Path(__file__).resolve().parent;R=B/'receipts';D=B/'downloads';D.mkdir(exist_ok=True)
def read(p):return json.loads((R/p).read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fetch(url,p,h,size=None):
 assert url.startswith(('https://deb.debian.org/debian/','https://deb.debian.org/debian-security/','https://archive.debian.org/debian-security/'))
 url=url.replace('https://deb.debian.org/debian-security/','https://archive.debian.org/debian-security/')
 p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  tmp=p.with_suffix(p.suffix+'.part');subprocess.run(['curl','-fsSL','--retry','2','--max-time','120',url,'-o',str(tmp)],check=True)
  if digest(tmp)!=h or size is not None and tmp.stat().st_size!=size:raise ValueError('hash/size mismatch '+url)
  tmp.rename(p)
 if digest(p)!=h or size is not None and p.stat().st_size!=size:raise ValueError('cached mismatch '+str(p))
 return p
man={g:read(f'arm-abi-plan/bullseye-{g}-packages.json')for g in ['toolchain','target']};q=read('qemu-user-packages.json');sdl=read('arm-abi-plan/sdl-source-receipt.json');extras=read('arm-abi-build/extra-packages-receipt.json')['packages']
sources={}
for d in man.values():
 for s in d['sources']:sources[s['sha256']]=s
qs=q['source'];sources[qs['index_sha256']]={'url':qs['index_url'],'sha256':qs['index_sha256'],'size_bytes':qs['index_size_bytes'],'inrelease_url':qs['inrelease_url'],'inrelease_sha256':qs['inrelease_sha256']}
sources[sdl['index_sha256']]={'url':'https://deb.debian.org/debian/dists/trixie/main/source/Sources.xz','sha256':sdl['index_sha256'],'inrelease_url':qs['inrelease_url'],'inrelease_sha256':sdl['inrelease_sha256']}
indextexts={};verified=[]
for h,s in sources.items():
 release=fetch(s['inrelease_url'],D/'index'/('release-'+s['inrelease_sha256']),s['inrelease_sha256'])
 g=subprocess.run(['gpg','--homedir',str(B/'gpg-home'),'--batch','--no-default-keyring','--keyring','/usr/share/keyrings/debian-archive-keyring.gpg','--status-fd','1','--verify',str(release)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (D/'index'/('signature-'+s['inrelease_sha256']+'.log')).write_text(g.stdout)
 if g.returncode or '[GNUPG:] VALIDSIG 'not in g.stdout:raise ValueError('signature invalid')
 relpath=s['url'].split('/dists/')[1].split('/',1)[1]
 lines=[line.split()for line in release.read_text().splitlines() if line.strip().endswith(' '+relpath)]
 signed=[x for x in lines if len(x)==3 and x[0]==h]
 if not signed:raise ValueError('index not bound by signed release '+s['url'])
 n=int(signed[0][1]);idx=fetch(s['url'],D/'index'/h,h,n)
 indextexts[h]=lzma.decompress(idx.read_bytes()).decode();verified.append({'url':s['url'],'sha256':h,'release_sha256':digest(release),'signature_verified':True})
 print('INDEX_VERIFIED',s['url'],flush=True)
(B/'index-verification.json').write_text(json.dumps(verified,indent=2)+'\n')
def stanzas(t):
 for para in t.split('\n\n'):
  d={};key=None
  for line in para.splitlines():
   if line.startswith((' ','\t'))and key:d[key]+='\n'+line
   elif ':'in line:key,val=line.split(':',1);d[key]=val.strip()
  yield d
maps={h:{x.get('Filename'):x for x in stanzas(t)if x.get('Filename')}for h,t in indextexts.items()}
allpk=[]
for group,d in man.items():
 for p in d['packages']:allpk.append((group,p))
for p in extras:allpk.append(('target-extra',dict(p,filename='pool/'+p['url'].split('/pool/')[1])))
for p in q['packages']:allpk.append(('qemu',p))
for group,p in allpk:
 found=[x[p['filename']]for x in maps.values()if p['filename']in x]
 if not any(x.get('SHA256')==p['sha256'] and x.get('Version')==p['version'] and int(x.get('Size','0'))==p['size_bytes']for x in found):raise ValueError('package not signed-index matched '+p['name'])
for p in sdl['files']:
 src=[x for x in stanzas(indextexts[sdl['index_sha256']])if x.get('Package')=='libsdl2'and x.get('Version')==sdl['source_version']]
 if len(src)!=1 or f"{p['sha256']} {p['size']} {p['name']}"not in src[0].get('Checksums-Sha256',''):raise ValueError('SDL source not signed-index matched')
def get(item):
 group,p=item;path=fetch(p['url'],D/group/Path(p['url']).name,p['sha256'],p['size_bytes']);print('PACKAGE_VERIFIED',group,p['name'],flush=True);return group,p,path
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:downloaded=list(pool.map(get,allpk))
for p in sdl['files']:fetch(p['url'],D/'sdl'/p['name'],p['sha256'],p['size'])
# Extract only after every package/source identity and signature check passed.
for group,p,path in downloaded:
 root=B/('target'if group=='target-extra'else group);root.mkdir(exist_ok=True);subprocess.run(['dpkg-deb','-x',str(path),str(root)],check=True)
(B/'RESTORED.json').write_text(json.dumps({'packages':len(downloaded),'source_files':3,'signatures_and_hashes_verified':True,'host_installation':False,'maintainer_scripts':False,'binfmt_registered':False,'records':[{'group':g,'name':p['name'],'version':p['version'],'sha256':p['sha256']}for g,p,_ in downloaded]},indent=2)+'\n')
print('RESTORED',len(downloaded),flush=True)
