# SPDX-License-Identifier: MIT
"""Compile frozen observers in the pinned Redux LuaJIT; never start guest/media."""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];PRIVATE=Path(__file__).resolve().parent.parent/'private'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(c,m):
 if not c:raise ValueError(m)
def run(source,label,tests=None):
 source=Path(source).resolve();work=PRIVATE/label;need(not work.exists(),'Fresh compiler output');work.mkdir();profile=work/'profile';profile.mkdir()
 app=ROOT/'private/tools/redux/squashfs-root/AppRun';need(sha(app)=='bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','Pinned runtime')
 paths=sorted(source.glob('*.lua'));need(len(paths)>=3,'Observer sources')
 tests=Path(tests).resolve()if tests else None
 before={str(p):sha(p)for p in [app,*paths,*([tests]if tests else[])]}
 script='''local initial=tonumber(PCSX.getCPUCycles());local count=0;local cases=0
local ok,err=xpcall(function()
 assert(initial==0,'Zero guest cycles before compile');assert(jit and jit.version,'Pinned LuaJIT')
 for _,p in ipairs(PATHS)do assert(loadfile(p));count=count+1 end
 if TESTS then cases=assert(loadfile(TESTS))();assert(cases==21,'Exact bounded callback cases')end
end,debug.traceback)
local final=tonumber(PCSX.getCPUCycles());if final~=0 then ok=false;err='Guest advanced'end
local f=assert(io.open(STATUS,'wb'));f:write(tostring(ok),'\\n',initial,'\\n',final,'\\n',count,'\\n',jit.version,'\\n',cases,'\\n',tostring(err or''));f:close()
PCSX.quit(ok and 0 or 3)
'''.replace('PATHS','{'+','.join(json.dumps(str(p))for p in paths)+'}').replace('STATUS',json.dumps(str(work/'status.txt'))).replace('TESTS',json.dumps(str(tests))if tests else'false')
 (work/'validate.lua').write_text(script)
 env=os.environ.copy();env.update(HOME=str(profile/'home'),XDG_CONFIG_HOME=str(profile/'config'),XDG_CACHE_HOME=str(profile/'cache'),XDG_DATA_HOME=str(profile/'data'),XDG_STATE_HOME=str(profile/'state'),SDL_AUDIO_DRIVER='dummy',SDL_AUDIODRIVER='dummy',MALLOC_ARENA_MAX='2')
 cmd=[str(app),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(profile),'-exec','dofile('+json.dumps(str(work/'validate.lua'))+')']
 (work/'launch-once.marker').write_text('Compiler-only. No -run or media argument.\n')
 t=time.monotonic()
 with(work/'runtime.log').open('xb')as log:
  p=subprocess.Popen(cmd,cwd=profile,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT)
  try:rc=p.wait(timeout=25)
  except subprocess.TimeoutExpired:p.terminate();rc=p.wait(timeout=3)
  finally:p.stdin.close()
 status=(work/'status.txt').read_text().splitlines()if(work/'status.txt').exists()else[];after={str(p):sha(p)for p in [app,*paths,*([tests]if tests else[])]}
 result={'passed':rc==0 and len(status)>=5 and status[0]=='true'and status[1:3]==['0','0']and int(status[3])==len(paths)and before==after,'returncode':rc,'callback_cases':int(status[5])if len(status)>5 and status[5].isdigit()else 0,'callback_fixture_sha256':sha(tests)if tests else None,'compiler_processes':1,'game_processes':0,'guest_cycles_before':int(status[1])if len(status)>1 else None,'guest_cycles_after':int(status[2])if len(status)>2 else None,'source_sha256':{p.name:sha(p)for p in paths},'inputs_unchanged':before==after,'host_seconds':time.monotonic()-t,'status':status,'command':cmd,'app_sha256':sha(app)}
 (work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('label');p.add_argument('--tests',type=Path);a=p.parse_args();r=run(a.source,a.label,a.tests);raise SystemExit(not r['passed'])
