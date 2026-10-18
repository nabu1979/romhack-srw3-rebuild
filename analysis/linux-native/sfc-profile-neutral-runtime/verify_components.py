#!/usr/bin/env python3
"""Read-only production source/include pins and declared migration audit."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PUBLIC=ROOT/'public'
FLAGS=['-std=c++17']
FLAGS += ['-I'+str(PUBLIC/p) for p in ('scene1-source-adapter','scene1-actor-mapping','sfc-growth-input','sfc-mech-input','sfc-prepared-input','sfc-core')]
FLAGS += ['-I'+str(ROOT/'psxrecomp/runtime/include')]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sources():
 names=(HERE/'sources.list').read_text().splitlines()
 require(len(names)==31 and len(set(names))==31,'exact 31 production host TUs required')
 forbidden=('sfc-profile-session/','sfc-profile-rifle-adapter/','sfc-card-owner-bridge/')
 require(not any(x.startswith(forbidden) for x in names),'old v1-dependent TU')
 require(not any(x.endswith('/runtime_bridge.cpp') and x!='sfc-profile-neutral-runtime/runtime_bridge.cpp' for x in names),'old private owner bridge')
 return names
def closure():
 files=set()
 for name in sources():
  raw=subprocess.check_output(['c++',*FLAGS,'-MM',str(PUBLIC/name)],text=True,cwd=ROOT)
  for dep in raw.replace('\\\n',' ').split(':',1)[1].split():
   path=(ROOT/dep).resolve();relative=str(path.relative_to(ROOT))
   require(not relative.startswith('public/sfc-profile-session/'),'v1 header in actual include closure')
   files.add(relative)
 return files

def verify():
 pins=json.loads((HERE/'dependency_pins.json').read_text())
 for name,expected in pins['files'].items():require(digest(ROOT/name)==expected,'pin differs: '+name)
 require(closure()<=set(pins['files']),'new/unpinned include dependency')
 for path in ('sfc-profile-rifle-neutral/create_components.py','sfc-profile-card-neutral/verify_migration.py'):
  subprocess.run([sys.executable,'-B',str(PUBLIC/path)],check=True)
 # Reconfirm old fixed native ranges/static fields stayed byte-for-byte numeric
 # sequences in the extracted rifle endpoint, not broadened approximations.
 old=(PUBLIC/'sfc-profile-rifle-adapter/runtime_bridge.cpp').read_text();new=(PUBLIC/'sfc-profile-rifle-neutral/rifle_endpoint.cpp').read_text()
 def numbers(text,name):
  s=re.search(r'\b'+name+r'\[\]\s*=\s*\{(.*?)\};',text,re.S).group(1);s=re.sub(r'//[^\n]*','',s)
  return [int(n,0) for n in re.findall(r'0x[0-9a-fA-F]+|\b[0-9]+\b',s)]
 for name in ('extra_native_ranges','static_spans'):require(numbers(old,name)==numbers(new,name),'rifle guard spans changed')
 print('PASS',len(pins['files']),'production/dependency pins; 31 fresh TUs; complete local include closure; v2 only')
if __name__=='__main__':verify()
