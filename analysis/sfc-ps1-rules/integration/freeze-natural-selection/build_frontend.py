# SPDX-License-Identifier: MIT
"""Compile our frontend and one private, passively instrumented CPU copy.
Use already-approved, separately installed fixed-commit bsnes source/objects.
No download, install, original-source changes, or emulator execution.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def main():
    p=argparse.ArgumentParser();p.add_argument('--provenance',required=True);p.add_argument('--upstream-dir',required=True);p.add_argument('--objects-dir',required=True);p.add_argument('--output-dir',required=True);a=p.parse_args()
    upstream=Path(a.upstream_dir).resolve();objects=Path(a.objects_dir).resolve();out=Path(a.output_dir)
    require(not out.exists() and not out.is_symlink(),'Output directory must be new')
    pins=json.loads(Path(a.provenance).read_text())
    for name,value in pins['objects'].items():require(sha(objects/name)==value,'Object hash changed: '+name)
    for name,value in pins['compile_api_files'].items():require(sha(upstream/name)==value,'API hash changed: '+name)
    original=upstream/'bsnes/sfc/cpu/cpu.cpp';source=original.read_text()
    require(sha(original)=='3603a83cb05507e413d159e50a9f03156e930d12de7f6cfa4caaadd25c5515b4','CPU source hash changed')
    needle='  if(!status.interruptPending) return instruction();'
    require(source.count(needle)==1 and source.count('CPU cpu;')==1,'Unexpected CPU layout')
    source=source.replace('CPU cpu;','extern void (*naturalObserver)(CPU&,bool);\nCPU cpu;').replace(needle,'  if(!status.interruptPending) {\n    if(naturalObserver) naturalObserver(*this,true);\n    instruction();\n    if(naturalObserver) naturalObserver(*this,false);\n    return;\n  }')
    out.mkdir(parents=True);out=out.resolve();(out/'observed_cpu.cpp').write_text(source)
    flags=['-std=c++17','-O0','-fno-strict-aliasing','-fwrapv','-Wno-multichar','-Wno-narrowing','-DGB_INTERNAL','-DGB_DISABLE_DEBUGGER','-DGB_DISABLE_CHEATS','-D_GNU_SOURCE','-DGB_VERSION="1.0.2"','-DNDEBUG','-I'+str(upstream),'-I'+str(upstream/'bsnes')]
    commands=[['g++','-c',str(HERE/'frontend.cpp'),'-o',str(out/'frontend.o'),*flags],['g++','-c',str(out/'observed_cpu.cpp'),'-o',str(out/'observed_cpu.o'),*flags,'-I'+str(upstream/'bsnes/sfc/cpu')]]
    for name,hook in [('stock-probe',False),('observed-probe',True)]:
        commands.append(['g++','-o',str(out/name)]+[str(out/'observed_cpu.o') if hook and i==22 else str(objects/f'{i}.o') for i in range(33)]+[str(out/'frontend.o'),'-ldl','-lm','-pthread'])
    for command in commands:subprocess.run(command,check=True,timeout=90)
    evidence=dict(commands=commands,cpu_source_original_sha256=sha(original),cpu_source_private_copy_sha256=sha(out/'observed_cpu.cpp'),replaced_object_index=22,source_sha256=sha(HERE/'frontend.cpp'),observer_sha256=sha(HERE/'observer.inc'),binaries={x:sha(out/x) for x in ['stock-probe','observed-probe']},existing_objects_unchanged=all(sha(objects/n)==h for n,h in pins['objects'].items()))
    (out/'build.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps(evidence['binaries']))
if __name__=='__main__':main()
