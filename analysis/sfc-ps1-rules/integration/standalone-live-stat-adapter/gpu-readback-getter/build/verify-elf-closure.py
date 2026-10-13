if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
from pathlib import Path
import hashlib,json,re,subprocess,sys
base=Path(__file__).resolve().parent
binary=Path(sys.argv[1]).resolve();tag=sys.argv[2]
private=base/'dependencies/sysroot/usr/lib/x86_64-linux-gnu';system=[Path('/usr/lib/x86_64-linux-gnu'),Path('/lib/x86_64-linux-gnu')]
queue=[binary];seen={};missing=[]
while queue:
 p=queue.pop().resolve()
 if str(p) in seen:continue
 text=subprocess.check_output(['readelf','-d',str(p)],text=True,stderr=subprocess.DEVNULL)
 needs=re.findall(r'Shared library: \[(.*?)\]',text)
 local=[Path(x.replace('$ORIGIN',str(p.parent))) for r in re.findall(r'\((?:RUNPATH|RPATH)\).*\[(.*?)\]',text) for x in r.split(':')]
 seen[str(p)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'needs':needs,'rpath':[str(x) for x in local]}
 for n in needs:
  candidate=next((d/n for d in [private,*local,*system] if (d/n).exists()),None)
  if candidate:queue.append(candidate)
  else:missing.append({'from':str(p),'soname':n})
result={'status':'pass' if not missing else 'fail','binary':str(binary),'binary_sha256':seen[str(binary)]['sha256'],'ld_library_path':str(private),'static_only':True,'excludes':'dlopen driver/plugins and runtime symbol-version validation','libraries':seen,'missing':missing}
(base/f'elf-{tag}-closure.json').write_text(json.dumps(result,indent=2)+'\n')
if missing:raise RuntimeError(missing)
print('Static ELF closure pass:',len(seen)-1,'library files; binary SHA256',result['binary_sha256'])
