from pathlib import Path
import subprocess, concurrent.futures, os, json, hashlib
base=Path(__file__).resolve().parents[1]
r=base/'private/aarch64-toolchain-root'; g=base/'private/project/generated'; o=base/'private/aarch64-game-objects';o.mkdir(exist_ok=True)
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(r/'usr/lib/x86_64-linux-gnu')
cc=r/'usr/bin/aarch64-linux-gnu-gcc-14'
def build(p):
 out=o/(p.stem+'.o');cmd=[str(cc),'--sysroot='+str(r),'-std=gnu11','-O0','-I'+str(base/'psxrecomp/runtime/include'),'-I'+str(g),'-c',str(p),'-o',str(out)]
 subprocess.run(cmd,env=env,check=True)
 h=subprocess.check_output(['readelf','-h',str(out)],text=True)
 assert 'AArch64' in h and 'REL (Relocatable file)' in h
 print(p.name,flush=True)
 return {'source':p.name,'object':out.name,'size':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(build,sorted(g.glob('*.c'))))
report={'compiler':'Debian GCC 14.2.0-19cross1','target':'aarch64-linux-gnu','flags':['-std=gnu11','-O0','--sysroot=isolated Debian cross root'],'count':len(results),'result':'compiled to AArch64 REL objects only; not linked or executed','objects':results}
(base/'public/aarch64-game-objects-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('compiled',len(results),'objects',flush=True)
