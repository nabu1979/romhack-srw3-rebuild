#!/usr/bin/env python3
"""Isolated self-authored fixtures only. No game image or saved RAM is opened."""
import hashlib,json,os,resource,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PRIVATE=ROOT/'private'
APP=PRIVATE/'redux-396/squashfs-root';BIOS=APP/'usr/share/pcsx-redux/resources/openbios.bin'
ORIGINAL='bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec'
BIOS_SHA='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'
def need(v,m):
 if not v:raise ValueError(m)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def dump(p,d):Path(p).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
def lua(x):
 if x is None:return 'nil'
 if isinstance(x,bool):return str(x).lower()
 if isinstance(x,(int,float)):return str(x)
 if isinstance(x,str):return json.dumps(x)
 if isinstance(x,list):return '{'+','.join(lua(a)for a in x)+'}'
 if isinstance(x,dict):return '{'+','.join('['+lua(k)+']='+lua(v)for k,v in x.items())+'}'
 raise TypeError(x)
def spec(path=None):
 if path:
  p=Path(path).resolve();d=json.loads(p.read_text())
  need(d.get('root_review_approved')is True and d.get('purpose')=='self_authored_no_disc_fixtures','Root binary review required')
  need(d['kind']in('control','getter'),'build kind');d['review_receipt']=str(p);d['review_receipt_sha256']=sha(p)
 else:d={'kind':'original','binary':str(APP/'AppRun'),'binary_sha256':ORIGINAL,'library_dir':str(APP/'usr/lib')}
 need(sha(d['binary'])==d['binary_sha256'],'binary pin changed');need(sha(BIOS)==BIOS_SHA,'OpenBIOS pin changed')
 d['bios']=str(BIOS);d['bios_sha256']=BIOS_SHA;return d

def protect():
 paths={APP/'AppRun',BIOS}
 for name in ('phase76-standalone-media','phase75-standalone-adapter'):
  for p in json.loads((PRIVATE/name/'protected-before.json').read_text()):
   f=Path(p);f=f if f.is_absolute()else ROOT/f
   if f.is_file():paths.add(f)
 paths.update(p for p in PRIVATE.rglob('*.mcd') if not p.is_relative_to(HERE) and not p.is_relative_to(PRIVATE/'phase77-redux-fifo-build'))
 for p in PRIVATE.glob('phase76*'):
  paths.update(p.rglob('*')if p.is_dir()else [p])
 return {str(p):sha(p)for p in sorted(paths)if p.is_file()}
def limits():
 resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
def launch(root,source,build):
 env=os.environ.copy();env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'config'),XDG_CACHE_HOME=str(root/'cache'),XDG_DATA_HOME=str(root/'data'),FIXTURE_RUN=str(root),FIXTURE_SOURCE=str(HERE),MALLOC_ARENA_MAX='2')
 if build.get('library_dir'):env['LD_LIBRARY_PATH']=build['library_dir']
 for k in('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME'):Path(env[k]).mkdir()
 cmd=[build['binary'],'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(root),'-memcard1',str(root/'new-card1.mcd'),'-memcard2',str(root/'new-card2.mcd'),'-bios',str(BIOS),'-exec','dofile('+json.dumps(str(HERE/source))+')']
 dump(root/'command.json',{'argv':cmd,'build':build,'launch_paused':True,'env_overrides':{k:env[k]for k in('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME','FIXTURE_RUN')}})
 t=time.monotonic();timeout=False
 with(root/'runtime.log').open('xb')as f:
  proc=subprocess.Popen(cmd,cwd=root,env=env,stdin=subprocess.PIPE,stdout=f,stderr=subprocess.STDOUT,preexec_fn=limits)
  try:rc=proc.wait(timeout=25)
  except subprocess.TimeoutExpired:
   timeout=True;proc.terminate()
   try:rc=proc.wait(timeout=2)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
  finally:proc.stdin.close()
 r={'returncode':rc,'timeout':timeout,'wall_seconds':time.monotonic()-t,'mips_sha256':sha(root/'self-authored-mips.bin')}
 if(root/'result.json').exists():r['evidence']=json.loads((root/'result.json').read_text())
 dump(root/'process.json',r);return r
