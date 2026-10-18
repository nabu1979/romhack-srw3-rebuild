#!/usr/bin/env python3
"""Local fallback for approved pinned source, translating explicit CMake source lists only."""
from pathlib import Path
import re, hashlib, subprocess, concurrent.futures
import argparse
ap=argparse.ArgumentParser(); ap.add_argument('framework_root', type=Path)
root=ap.parse_args().framework_root.resolve()
r=root/'recompiler'; b=r/'build-manual'; b.mkdir(exist_ok=True)
t=(r/'CMakeLists.txt').read_text()
def entries(label):
 return re.search(label+r'\s*\((.*?)\)',t,re.S).group(1).split()[1:]
rabbit=entries('target_sources')
# target_sources adds PRIVATE after the target name.
rabbit=rabbit[1:]
game=re.search(r'set\(PSXRECOMP_GAME_SOURCES\s+(.*?)\)',t,re.S).group(1).split()
bios=re.search(r'add_executable\(psxrecomp-bios\s+(.*?)\)',t,re.S).group(1).split()
toml=['src/ps1_exe_parser.cpp','src/main_toml.cpp']
htext=(root/'runtime/codegen_hash_sources.cmake').read_text()
files=re.findall(r'\$\{PSXRECOMP_CODEGEN_HASH_ROOT\}/([^\s)]+)',htext)
h=hashlib.sha256(b''.join((root/f).read_bytes().replace(b'\r\n', b'\n') for f in files if (root/f).exists())).hexdigest()[:8]
(b/'psxrecomp_baked_codegen_hash.h').write_text('#pragma once\n#define PSX_OVERLAY_CODEGEN_HASH 0x'+h+'u\n')
incs=['include','src','lib/rabbitizer/include','lib/rabbitizer/cplusplus/include','lib/rabbitizer/tables','lib/fmt/include','lib/toml11','lib/ELFIO']
flags=['-O1','-DFMT_CONSTEVAL=']+['-I'+str(r/x) for x in incs]+['-I'+str(b)]
all_src=sorted(set(rabbit+game+bios+toml+['lib/fmt/src/format.cc','lib/fmt/src/os.cc']))
def obj(s): return b/(s.replace('/','_')+'.o')
def compile(s):
 o=obj(s)
 if o.exists() and o.stat().st_mtime>(r/s).stat().st_mtime: return
 cmd=(['gcc','-std=c99'] if s.endswith('.c') else ['g++','-std=c++20'])+flags+['-c',str(r/s),'-o',str(o)]
 print('compile',s,flush=True); subprocess.run(cmd,check=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: list(pool.map(compile,all_src))
for name,src in [('psxrecomp-game',game),('psxrecomp-bios',bios),('psxrecomp-toml',toml)]:
 subprocess.run(['g++','-o',str(b/name)]+[str(obj(x)) for x in dict.fromkeys(src+rabbit+['lib/fmt/src/format.cc','lib/fmt/src/os.cc'])],check=True)
print('built',b,'hash',h)
