"""Compile only our tiny frontend, linking verified EXISTING bsnes objects.
Never downloads software and never modifies --objects-dir or --upstream-dir.
The manifest is pinned to the already-approved object/header set used here.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
from inspect_final import write_new_json
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--objects-dir',required=True);p.add_argument('--upstream-dir',required=True)
 p.add_argument('--output-dir',required=True);p.add_argument('--provenance',default=str(HERE/'frontend-provenance.json'))
 a=p.parse_args();objects=Path(a.objects_dir).resolve();upstream=Path(a.upstream_dir).resolve();out=Path(a.output_dir)
 if out.exists() or out.is_symlink():raise FileExistsError('Output directory must be fresh')
 expected=json.loads(Path(a.provenance).read_text())
 for name,h in expected['objects'].items():
  if hashlib.sha256((objects/name).read_bytes()).hexdigest()!=h:raise ValueError('Existing object mismatch: '+name)
 for name,h in expected['compile_api_files'].items():
  if hashlib.sha256((upstream/name).read_bytes()).hexdigest()!=h:raise ValueError('Existing API mismatch: '+name)
 source=HERE/'final_frontend.cpp'
 if hashlib.sha256(source.read_bytes()).hexdigest()!=expected['frontend_source_sha256']:raise ValueError('Frontend source changed; re-review provenance')
 out.mkdir(parents=True);out=out.resolve();obj=out/'frontend.o';exe=out/'final-probe'
 common=['-std=c++17','-O0','-fno-strict-aliasing','-fwrapv','-Wno-multichar','-Wno-narrowing',
  '-DGB_INTERNAL','-DGB_DISABLE_DEBUGGER','-DGB_DISABLE_CHEATS','-D_GNU_SOURCE','-DGB_VERSION="1.0.2"','-DNDEBUG']
 commands=[['g++','-c',str(source),'-o',str(obj)]+common+['-I'+str(upstream),'-I'+str(upstream/'bsnes')],
  ['g++','-o',str(exe)]+[str(objects/f'{i}.o') for i in range(33)]+[str(obj),'-ldl','-lm','-pthread']]
 records=[]
 for command in commands:
  run=subprocess.run(['taskset','-c',str(min(os.sched_getaffinity(0)))]+command,capture_output=True,text=True,timeout=60)
  records.append(dict(command=command,returncode=run.returncode,stderr=run.stderr))
  if run.returncode:raise RuntimeError(run.stderr)
 result=dict(steps=records,executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
  frontend_source_sha256=expected['frontend_source_sha256'],objects=expected['objects'],compile_api_files=expected['compile_api_files'],affinity_cores=1,timeout_seconds_per_step=60)
 write_new_json(out/'build.json',result);print(json.dumps({'binary':str(exe),'sha256':result['executable_sha256']}))
if __name__=='__main__':main()
