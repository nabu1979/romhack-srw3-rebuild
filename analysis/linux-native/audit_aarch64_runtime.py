"""Read-only ELF audit; never invokes the foreign executable or ldd."""
from pathlib import Path
import subprocess,re,json,hashlib
b=Path(__file__).resolve().parents[1];exe=b/'private/project-aarch64/build/SRW3_UI_Native_Prototype';root=b/'private/aarch64-runtime-root'
def readelf(flag,p):return subprocess.check_output(['readelf',flag,str(p)],text=True)
def info(p):
 h=readelf('-h',p);d=readelf('-d',p);v=readelf('-V',p)
 return {'machine':re.search(r'Machine:\s+(.+)',h).group(1),'needed':re.findall(r'Shared library: \[(.*?)\]',d),'version_requirements':sorted(set(re.findall(r'Name: ((?:GLIBC|GLIBCXX|CXXABI|GCC|OPENSSL|ZLIB)_[\w.]+)',v))),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
r={'date_utc':'2026-10-18','executed':False,'configuration':'Debian cross-link experiment; SDL2, software GPU, OpenGL/Vulkan/UI/netplay/rewind OFF','executable':info(exe),'interpreter':'/lib/ld-linux-aarch64.so.1','runpath':re.findall(r'Library runpath: \[(.*?)\]',readelf('-d',exe)),'dependency_closure':{},'unresolved':[]}
queue=r['executable']['needed'][:]
while queue:
 name=queue.pop(0)
 if name in r['dependency_closure']:continue
 paths=[root/'usr/lib/aarch64-linux-gnu'/name,root/'usr/lib/aarch64-linux-gnu/pulseaudio'/name,root/'usr/lib'/name]
 p=next((x for x in paths if x.exists()),None)
 if p is None:r['unresolved'].append(name);continue
 d=info(p);r['dependency_closure'][name]=d;queue.extend(x for x in d['needed'] if x not in r['dependency_closure'])
r['direct_opengl_dependency']=any(re.match(r'lib(?:GL|EGL|GLES)',n) for n in r['executable']['needed'])
r['undefined_gl_symbols']=re.findall(r'\b(?:gl|egl)[A-Z]\w+', '\n'.join(x for x in readelf('-Ws',exe).splitlines() if ' UND ' in x))
r['limitations']=['No ARM execution','Not a PortMaster release ABI','No handheld performance/input/display verification','Interpreter fallback remains; no full-AOT claim','SFC/skip independent modules are not linked into game behavior']
assert r['executable']['machine']=='AArch64'
assert not r['unresolved']
assert not r['direct_opengl_dependency'] and not r['undefined_gl_symbols']
(b/'public/aarch64-runtime-validation.json').write_text(json.dumps(r,indent=2)+'\n')
print('AArch64 executable audited; closure libraries:',len(r['dependency_closure']))
