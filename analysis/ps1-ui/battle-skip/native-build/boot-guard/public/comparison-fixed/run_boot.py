# SPDX-License-Identifier: MIT
"""One marked read-only stage observation of supplied SHA-gated media."""
import argparse,hashlib,json,os,resource,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[4]
APP=ROOT/'private/tools/redux/squashfs-root/AppRun';BIOS=APP.parent/'usr/share/pcsx-redux/resources/openbios.bin'
PINS={'app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def need(ok,message):
 if not ok:raise ValueError(message)
def lua(v):
 if isinstance(v,dict):return '{'+','.join('['+lua(str(k))+']='+lua(a)for k,a in v.items())+'}'
 if isinstance(v,(list,tuple)):return '{'+','.join(map(lua,v))+'}'
 if isinstance(v,str):return json.dumps(v)
 if isinstance(v,bool):return str(v).lower()
 return str(v)
def run(out,timeout=120,host_only=False):
 need(1<=timeout<=120,'Finite timeout');need(sha(APP)==PINS['app']and sha(BIOS)==PINS['bios'],'Pinned existing runtime');need(not(out/'launch-once.json').exists(),'Never silently repeat launch')
 observer=HERE/'observe_boot.lua';m=json.loads((out/'manifest.json').read_text()) if not host_only else None
 if m:need(sha(Path(m['disc_path']))==m['disc_sha256'],'Pinned media bytes');need(sha(Path(m['cue_path']))==m['cue_sha256'],'Pinned cue');(out/'manifest.lua').write_text('return '+lua(m)+'\n')
 runtime=out/'runtime';runtime.mkdir();env=os.environ.copy();env.update(HOME=str(runtime/'home'),XDG_CONFIG_HOME=str(runtime/'config'),XDG_CACHE_HOME=str(runtime/'cache'),XDG_DATA_HOME=str(runtime/'data'),XDG_STATE_HOME=str(runtime/'state'),PS1_BOOT_GUARD=str(out),MALLOC_ARENA_MAX='2',SDL_AUDIO_DRIVER='dummy',SDL_AUDIODRIVER='dummy')
 script=out/'host.lua'if host_only else observer
 cmd=[str(APP),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(runtime),'-memcard1',str(runtime/'card1.mcd'),'-memcard2',str(runtime/'card2.mcd'),'-bios',str(BIOS)]
 if m:cmd+=['-iso',m['cue_path']]
 launch='dofile('+json.dumps(str(script))+')'
 if not host_only:
  launch='local ffi=require("ffi");ffi.cdef[[void _exit(int);]];local ok,err=xpcall(function()'+launch+';assert(type(_G.PS1_BOOT_GUARD_HANDLES)=="table" and #_G.PS1_BOOT_GUARD_HANDLES>0,"Persistent observer handles missing");collectgarbage("collect");collectgarbage("collect");for _,h in ipairs(_G.PS1_BOOT_GUARD_HANDLES)do assert(h:isEnabled(),"Retained breakpoint disabled")end end,debug.traceback);if not ok then local f=assert(io.open('+json.dumps(str(out/'setup-error.txt'))+',"w"));f:write(tostring(err));f:close();io.stdout:flush();io.stderr:flush();ffi.C._exit(3)end'
 cmd+=['-exec',launch]
 if m:cmd+=['-run']
 (out/'launch-once.json').write_text(json.dumps(dict(observer_sha256=sha(script),pins=PINS,command=cmd,manifest_sha256=sha(out/'manifest.lua')if m else None),indent=2)+'\n')
 def limit():os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
 start=time.monotonic();timed=False
 with(out/'runtime.log').open('xb')as log:
  p=subprocess.Popen(cmd,env=env,cwd=runtime,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limit)
  try:rc=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:timed=True;p.terminate();rc=p.wait(timeout=5)
  finally:p.stdin.close()
 result=dict(returncode=rc,timed_out=timed,wall_seconds=time.monotonic()-start,runtime_pins=PINS,host_ram_or_register_writes=0,snapshot_restore=False)
 if m:
  result['disc_unchanged']=sha(Path(m['disc_path']))==m['disc_sha256'];result['cue_unchanged']=sha(Path(m['cue_path']))==m['cue_sha256']
  result['observer']=json.loads((out/'observed.json').read_text())if(out/'observed.json').exists()else None
  result['capture_sha256']={p.name:sha(p)for p in out.glob('*aux.bin')}
 (out/'run.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--host-only',action='store_true');p.add_argument('--timeout',type=int,default=120);a=p.parse_args();r=run(a.out.resolve(),a.timeout,a.host_only);print(json.dumps(r,indent=2));raise SystemExit(r['returncode']!=0 or r['timed_out'])
