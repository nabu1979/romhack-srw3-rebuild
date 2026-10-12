# SPDX-License-Identifier: MIT
"""One bounded cold boot of a fresh self-authored disc under pinned Redux."""
import argparse,json,os,resource,subprocess,time
from fixture import *
APP=ROOT/'private/tools/redux/squashfs-root/AppRun'
BIOS=ROOT/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin'
PINS={'app':'bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'}

def lua(v):
    if isinstance(v,dict):return '{'+','.join('['+lua(str(k))+']='+lua(a) for k,a in v.items())+'}'
    if isinstance(v,list)or isinstance(v,tuple):return '{'+','.join(map(lua,v))+'}'
    if isinstance(v,str):return json.dumps(v)
    if isinstance(v,bool):return str(v).lower()
    return str(v)

def run(out,timeout):
    need(1<=timeout<=120,'Bounded fixture timeout')
    need(sha(APP.read_bytes())==PINS['app'] and sha(BIOS.read_bytes())==PINS['bios'],'Approved fixed Redux/OpenBIOS identities')
    m=json.loads((out/'manifest.json').read_text());need(sha((out/'fixture.bin').read_bytes())==m['disc_sha256'],'Self-authored fixture identity')
    need(not(out/'launch-once.json').exists(),'Never silently retry a fixture')
    observer=HERE/'observe.lua';(out/'manifest.lua').write_text('return '+lua(m)+'\n')
    (out/'launch-once.json').write_text(json.dumps(dict(observer_sha256=sha(observer.read_bytes()),manifest_sha256=sha((out/'manifest.lua').read_bytes()),pins=PINS),indent=2)+'\n')
    runtime=out/'runtime';runtime.mkdir();env=os.environ.copy();env.update(HOME=str(runtime/'home'),XDG_CONFIG_HOME=str(runtime/'config'),XDG_CACHE_HOME=str(runtime/'cache'),XDG_DATA_HOME=str(runtime/'data'),PS1_LOADER_FIXTURE=str(out),MALLOC_ARENA_MAX='2')
    cmd=[str(APP),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(runtime),'-memcard1',str(runtime/'card1.mcd'),'-memcard2',str(runtime/'card2.mcd'),'-bios',str(BIOS),'-iso',str(out/'fixture.cue'),'-exec','dofile('+json.dumps(str(observer))+')','-run']
    def limit():
        os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3))
    start=time.monotonic();timed=False
    with(out/'runtime.log').open('xb')as log:
        p=subprocess.Popen(cmd,env=env,cwd=runtime,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limit)
        try:rc=p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:timed=True;p.terminate();rc=p.wait(timeout=5)
        finally:p.stdin.close()
    r=dict(returncode=rc,timed_out=timed,wall_seconds=time.monotonic()-start,disc_unchanged=sha((out/'fixture.bin').read_bytes())==m['disc_sha256'],runtime_pins=PINS,host_ram_or_register_writes=0,snapshot_restore=False,actual_game_loaded=False)
    (out/'run.json').write_text(json.dumps(r,indent=2)+'\n');return r

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--timeout',type=int,default=90);a=p.parse_args();r=run(a.out.resolve(),a.timeout);print(json.dumps(r,indent=2));raise SystemExit(r['returncode']!=0 or r['timed_out'])
